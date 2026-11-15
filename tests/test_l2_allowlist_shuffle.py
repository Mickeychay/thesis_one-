"""Guardrails for the allowlist-shuffle diagnostic.

§3.7 measured that implicit proposals land at median rank 1 of the ~120 codes
offered, with 79% inside the top ten against 8.3% expected under uniform choice
(binomial p = 8e-158). Two explanations fit that equally well:

1. the model reads down the list and takes what comes first
2. the round-robin draw happens to put the most plausible codes first, because it
   takes the head of every category

Shuffling separates them. The *set* of codes offered must stay identical so only
position varies — if position drives selection the chosen codes move, and if
content drives it they do not.

The properties pinned here are what make the experiment valid rather than merely
different: membership preserved, order actually changed, reproducible from the
seed, and varying per case (one fixed permutation would just be a second fixed
ordering, testing nothing).
"""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.detector import L2SemanticDetector  # noqa: E402

SEED = 20260829


def make_l2(seed=None):
    l2 = L2SemanticDetector.__new__(L2SemanticDetector)
    l2.config = SimpleNamespace(L2_ALLOWLIST_SHUFFLE_SEED=seed)
    return l2


def allowlist(n=120):
    """A stand-in for the drawn allowlist: (code, info) pairs."""
    return [(f"{i:04d}", {"name": f"problem {i}"}) for i in range(n)]


def codes(drawn):
    return [c for c, _ in drawn]


class TestShufflePreservesMembership:
    """Changing which codes are offered would confound the experiment."""

    def test_same_codes_come_back(self):
        drawn = allowlist()
        out = make_l2(SEED)._maybe_shuffle_allowlist(drawn, "case text")
        assert set(codes(out)) == set(codes(drawn))

    def test_same_length(self):
        drawn = allowlist()
        out = make_l2(SEED)._maybe_shuffle_allowlist(drawn, "case text")
        assert len(out) == len(drawn)

    def test_no_duplicates_introduced(self):
        out = make_l2(SEED)._maybe_shuffle_allowlist(allowlist(), "case text")
        assert len(codes(out)) == len(set(codes(out)))

    def test_the_info_payload_travels_with_its_code(self):
        """A shuffle that decoupled code from name would corrupt the prompt."""
        out = make_l2(SEED)._maybe_shuffle_allowlist(allowlist(), "case text")
        for code, info in out:
            assert info["name"] == f"problem {int(code)}"


class TestShuffleChangesOrder:
    def test_order_differs_from_the_draw(self):
        drawn = allowlist()
        out = make_l2(SEED)._maybe_shuffle_allowlist(drawn, "case text")
        assert codes(out) != codes(drawn)

    def test_the_head_of_the_list_changes(self):
        """The finding is about the top of the list, so that must move."""
        drawn = allowlist()
        out = make_l2(SEED)._maybe_shuffle_allowlist(drawn, "case text")
        assert codes(out)[:10] != codes(drawn)[:10]


class TestShuffleIsReproducibleAndPerCase:
    def test_same_case_and_seed_give_the_same_order(self):
        a = make_l2(SEED)._maybe_shuffle_allowlist(allowlist(), "case A")
        b = make_l2(SEED)._maybe_shuffle_allowlist(allowlist(), "case A")
        assert codes(a) == codes(b)

    def test_different_cases_get_different_orders(self):
        """One fixed permutation would just be another fixed ordering."""
        a = make_l2(SEED)._maybe_shuffle_allowlist(allowlist(), "case A")
        b = make_l2(SEED)._maybe_shuffle_allowlist(allowlist(), "case B")
        assert codes(a) != codes(b)

    def test_different_seeds_give_different_orders(self):
        a = make_l2(SEED)._maybe_shuffle_allowlist(allowlist(), "case A")
        b = make_l2(SEED + 1)._maybe_shuffle_allowlist(allowlist(), "case A")
        assert codes(a) != codes(b)


class TestShuffleIsOffByDefault:
    """The shipped behaviour must be untouched unless a seed is set."""

    def test_no_seed_returns_the_draw_unchanged(self):
        drawn = allowlist()
        out = make_l2(None)._maybe_shuffle_allowlist(drawn, "case text")
        assert out is drawn

    def test_a_detector_without_config_does_not_raise(self):
        """Instances built via __new__ have no config attribute at all.

        Reading `self.config` directly raised AttributeError here, and prompt
        construction sits inside the broad handler around the L2 call — so a
        diagnostic switch would have become a fail-open. Two tests in
        test_l2_allowlist.py caught exactly that.
        """
        bare = L2SemanticDetector.__new__(L2SemanticDetector)
        drawn = allowlist()
        assert bare._maybe_shuffle_allowlist(drawn, "case text") is drawn

    def test_an_empty_draw_is_returned_as_is(self):
        empty = []
        assert make_l2(SEED)._maybe_shuffle_allowlist(empty, "case text") is empty


class TestShuffleReachesThePrompt:
    """The unit above is only useful if _format_l1_context honours it."""

    @pytest.fixture
    def detector(self):
        import json

        from h2l.config import get_config
        from h2l.detector import H2LDetectorV3

        config = get_config()
        config.LLM_TIMEOUT = 150.0
        det = H2LDetectorV3(
            config=config,
            taxonomy_path=str(ROOT / "data" / "problem_codes.json"),
            enable_l2=True,
            allow_exclusive_derived_only=False,
            l2_implicit_mode="discovery",
        )
        cases = json.loads(
            (ROOT / "data" / "expanded_ground_truth.json").read_text(encoding="utf-8")
        )
        cases = cases["cases"] if isinstance(cases, dict) else cases
        text = next(c for c in cases if c.get("split") == "test")["case_description"]
        return det, config, text

    def test_prompt_order_changes_but_membership_does_not(self, detector):
        import re

        det, config, text = detector
        l2 = det.l2_detector
        taxonomy = det.get_taxonomy()
        marker = "— หมวดที่ L1 ยังไม่พบ (ต้องอนุมานจากบริบท) —"

        def offered(seed):
            config.L2_ALLOWLIST_SHUFFLE_SEED = seed
            info = l2._format_l1_context(
                [], [], {}, taxonomy=taxonomy, full_text=text
            )
            return re.findall(r"^\s{2}(\S+):", info.split(marker)[-1], re.M)

        try:
            plain = offered(None)
            shuffled = offered(SEED)
        finally:
            config.L2_ALLOWLIST_SHUFFLE_SEED = None

        assert plain, "expected a discovery allowlist to be rendered"
        assert set(plain) == set(shuffled), "membership must be identical"
        assert plain != shuffled, "order must actually change"

    def test_prompt_ignores_scalar_taxonomy_metadata_without_changing_code_membership(self, detector):
        det, _config, text = detector
        taxonomy = {code: info for code, info in det.get_taxonomy().items() if isinstance(info, dict)}
        clean = det.l2_detector._format_l1_context([], [], {}, taxonomy=taxonomy, full_text=text)
        mixed = {**taxonomy, "_comment": "Taxonomy source note", "_revision": 3, "_optional": None}
        with_metadata = det.l2_detector._format_l1_context([], [], {}, taxonomy=mixed, full_text=text)
        assert with_metadata == clean
