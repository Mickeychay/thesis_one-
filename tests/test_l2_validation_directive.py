"""Guardrails for the swappable validation directive.

§3.2 measured that L2 issues 0-3 explicit rejections per run against hundreds of
candidates. Directive 4 of the prompt is the obvious suspect: it tells the model
to answer `is_valid=true` whenever it is unsure. If that instruction is the
cause, the validation layer's measured benefit comes from silence plus the
confidence demotion (§5.1) rather than from L2 ever disagreeing.

Making the directive swappable lets that be tested. The properties pinned here
are the ones that keep the experiment honest:

1. the default is byte-identical to the shipped prompt, so no published number
   can shift underneath us
2. only directive 4 changes — rules 1-3 and the JSON schema are untouched, so a
   difference cannot be attributed to some other policy change
3. no placeholder ever reaches the model
4. reading the switch cannot raise, because prompt construction sits inside the
   broad handler around the L2 call where an exception becomes a fail-open
"""

import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from h2l.detector import L2SemanticDetector  # noqa: E402

PLACEHOLDER = "__VALIDATION_DIRECTIVE__"


def prompt_for(choice):
    """Render the system prompt as configured, without touching an LLM."""
    detector = L2SemanticDetector.__new__(L2SemanticDetector)
    detector.config = (
        SimpleNamespace(L2_VALIDATION_DIRECTIVE=choice) if choice is not None else None
    )
    return detector.SYSTEM_PROMPT


class TestDefaultIsTheShippedPrompt:
    """Every number in RESULTS.md was measured with the permissive wording."""

    def test_default_matches_the_committed_prompt_byte_for_byte(self):
        """A refactor that altered the prompt would invalidate every result."""
        committed = subprocess.run(
            ["git", "show", "HEAD~1:h2l/detector.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if committed.returncode != 0:
            pytest.skip("git history unavailable")
        match = re.search(r'SYSTEM_PROMPT = """(.*?)"""', committed.stdout, re.S)
        if not match:
            pytest.skip("previous revision has no literal SYSTEM_PROMPT")
        assert prompt_for(None) == match.group(1)

    def test_no_config_gives_the_permissive_wording(self):
        assert "Be Permissive" in prompt_for(None)

    def test_explicit_permissive_gives_the_same_text(self):
        assert prompt_for("permissive") == prompt_for(None)

    def test_an_unrecognised_value_falls_back_to_permissive(self):
        """A typo must not silently produce a third, unintended policy."""
        assert prompt_for("nonsense") == prompt_for(None)

    @pytest.mark.parametrize("choice", [None, "permissive", "balanced", "BALANCED"])
    def test_the_placeholder_never_reaches_the_model(self, choice):
        assert PLACEHOLDER not in prompt_for(choice)


class TestBalancedChangesOnlyDirectiveFour:
    """A wider diff would confound the experiment with other policy changes."""

    def test_balanced_replaces_the_permissive_wording(self):
        text = prompt_for("balanced")
        assert "Be Permissive" not in text
        assert "ตัดสินตามหลักฐานในเคส" in text

    def test_case_is_ignored_when_selecting(self):
        assert prompt_for("BALANCED") == prompt_for("balanced")

    @pytest.mark.parametrize(
        "clause",
        [
            "ปัญหาครอบครัว = ปัญหาของผู้รับบริการ",  # rule 1
            '"ประวัติ" ≠ "หายแล้ว"',  # rule 2
            "Negation ที่ชัดเจน",  # rule 3
            "Implicit Problems: อนุมานจากบริบท",  # rule 5
        ],
    )
    def test_the_other_rules_are_untouched(self, clause):
        assert clause in prompt_for("permissive")
        assert clause in prompt_for("balanced")

    def test_the_json_schema_is_untouched(self):
        for field in ("validated_codes", "implicit_problems", "context_analysis"):
            assert field in prompt_for("balanced")

    def test_the_two_prompts_differ_only_around_directive_four(self):
        """Everything before rule 4 and after rule 5 must be identical."""
        a, b = prompt_for("permissive"), prompt_for("balanced")
        head = "3. **Negation ที่ชัดเจน**"
        tail = "5. **Implicit Problems"
        assert a.split(head)[0] == b.split(head)[0], "preamble drifted"
        assert a.split(tail)[1] == b.split(tail)[1], "schema section drifted"

    def test_balanced_asks_for_false_when_evidence_is_absent(self):
        """The whole point: an unsupported code should be rejected."""
        assert "is_valid=false" in prompt_for("balanced")


class TestReadingTheSwitchCannotRaise:
    """Prompt construction runs inside the broad handler around the L2 call.

    An exception here would be caught and reported as an L2 failure, converting a
    configuration switch into a fail-open — the failure mode this module has
    already had three of.
    """

    def test_an_instance_without_config_does_not_raise(self):
        bare = L2SemanticDetector.__new__(L2SemanticDetector)
        assert "Be Permissive" in bare.SYSTEM_PROMPT

    def test_a_config_without_the_attribute_does_not_raise(self):
        detector = L2SemanticDetector.__new__(L2SemanticDetector)
        detector.config = SimpleNamespace()
        assert "Be Permissive" in detector.SYSTEM_PROMPT

    def test_a_none_value_does_not_raise(self):
        assert "Be Permissive" in prompt_for(None)
