#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""H2L scoring must actually decide the ranking, and the control arm must not.

Two properties, one bug.

The control arm (added 2026-09-10) exists because every reported pair in table 4.6
changes two things at once: the H2L arm receives a query expanded with taxonomy
names and keywords, AND the problem-aware scoring formula. So the reported gain
cannot be attributed to the formula. `expand-*` holds the retriever fixed, expands
the query exactly as H2L does, and skips the scoring — making the effect
decomposable.

Writing that arm surfaced a defect in the H2L arms themselves. `h2l/core.py`
`_apply_h2l_scoring` writes its result to `rerank_score`. In
`h2l/retriever.py::RetrievalResult`, `final_score` is a property that reads
`rerank_score`, so the new score takes effect. But `eval/baselines.py` builds its
results with `type('Result', (), {...})`, where `final_score` is a plain attribute
fixed at construction. Sorting uses `final_score`. Measured on a real query:

    h2l-bm25       h2l_final_score=49.98   final_score=28.18 (BM25's own score)
    h2l-naive_rag  same shape
    h2l-hyde       same shape
    h2l-hybrid     RetrievalResult -> property -> H2L score does decide the order

So in three of the four reported H2L arms, the H2L score is computed and then
ignored by the sort. Those arms' reported gains over their baselines come from
query expansion alone.

These tests pin both the control arm's behaviour and the score-plumbing invariant,
so a fix can be verified and a regression cannot pass silently.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

INDEX = ROOT / "data/vector_db_lancedb/metadata.json"

CASE = "ชายอายุ 70 ปี ติดเตียงจากมะเร็งตับระยะสุดท้าย ไม่มีญาติ ค้างโรงพยาบาล"
PROBLEMS = [
    {
        "code": "C22",
        "name": "มะเร็งตับ",
        "severity": 4,
        "confidence": 0.9,
        "keywords": ["มะเร็ง", "ตับ", "ระยะท้าย"],
    }
]

# Arms whose baseline returns eval/baselines.py's plain `Result` class, where
# final_score is an attribute rather than a property. Listed explicitly so that
# fixing the plumbing makes the xfail-style test flip loudly instead of quietly.
PLAIN_RESULT_ARMS = ("h2l-bm25", "h2l-naive_rag", "h2l-hyde")


class TestStrategyRegistryHasThreeArmsPerPair(unittest.TestCase):
    """The decomposition only works if every pair has all three arms."""

    def test_each_pair_has_baseline_control_and_h2l(self):
        from evaluate_h2l_proper import STRATEGY_CONFIGS

        by_pair = {}
        for name, cfg in STRATEGY_CONFIGS.items():
            by_pair.setdefault(cfg.get("pair_id"), {})[cfg.get("group")] = name

        self.assertEqual(sorted(by_pair), [1, 2, 3, 4])
        for pair_id, arms in by_pair.items():
            self.assertEqual(
                sorted(arms),
                ["baseline", "control", "h2l"],
                f"pair {pair_id} is missing an arm: {arms}",
            )

    def test_control_arms_need_problems_but_do_not_claim_h2l(self):
        """A control arm that set use_h2l_unified would be an H2L arm."""
        from evaluate_h2l_proper import STRATEGY_CONFIGS

        for name, cfg in STRATEGY_CONFIGS.items():
            if cfg.get("group") != "control":
                continue
            self.assertTrue(
                cfg.get("needs_problems"),
                f"{name} must receive detected problems — it expands the query with them",
            )
            self.assertFalse(
                cfg.get("use_h2l_unified"),
                f"{name} must not build the H2L retriever",
            )
            self.assertTrue(cfg.get("use_query_expansion_control"))

    def test_control_arm_pairs_with_the_same_backbone_as_its_h2l_arm(self):
        """A mismatched backbone would reintroduce the confound being removed."""
        from evaluate_h2l_proper import STRATEGY_CONFIGS

        for name, cfg in STRATEGY_CONFIGS.items():
            if cfg.get("group") != "control":
                continue
            h2l_arm = next(
                other
                for other, other_cfg in STRATEGY_CONFIGS.items()
                if other_cfg.get("group") == "h2l"
                and other_cfg.get("pair_id") == cfg["pair_id"]
            )
            self.assertEqual(
                cfg["base_strategy"],
                STRATEGY_CONFIGS[h2l_arm]["base_strategy"],
                f"{name} and {h2l_arm} must share a backbone",
            )


class TestControlWrapperExpandsButDoesNotScore(unittest.TestCase):
    def test_wrapper_reuses_the_production_expansion_function(self):
        """Reimplementing expansion here would let the arms drift apart."""
        import inspect

        from evaluate_h2l_proper import QueryExpansionOnlyWrapper

        source = inspect.getsource(QueryExpansionOnlyWrapper)
        self.assertIn("expand_query_with_problems", source)
        # It must not apply scoring.
        self.assertNotIn("_apply_h2l_scoring", source)
        self.assertNotIn("calculate_final_score_probabilistic", source)

    def test_wrapper_passes_the_query_through_when_no_problems_given(self):
        from evaluate_h2l_proper import QueryExpansionOnlyWrapper

        seen = {}

        class Spy:
            def retrieve(self, query, top_k_override=None):
                seen["query"] = query
                return []

        wrapper = QueryExpansionOnlyWrapper(Spy(), config=None, shared_components=None)
        wrapper.retrieve(CASE, explicit_problems=None, top_k_override=5)
        self.assertEqual(seen["query"], CASE)

    def test_wrapper_sends_exactly_the_query_h2l_would_send(self):
        from h2l.core import DEFAULT_CONFIG_V3, expand_query_with_problems

        from evaluate_h2l_proper import QueryExpansionOnlyWrapper

        seen = {}

        class Spy:
            def retrieve(self, query, top_k_override=None):
                seen["query"] = query
                return []

        wrapper = QueryExpansionOnlyWrapper(Spy(), config=None, shared_components=None)
        wrapper.retrieve(CASE, explicit_problems=PROBLEMS, top_k_override=5)

        expected = expand_query_with_problems(CASE, PROBLEMS, DEFAULT_CONFIG_V3)
        self.assertEqual(seen["query"], expected)
        self.assertNotEqual(seen["query"], CASE, "the query was not expanded")


@unittest.skipUnless(INDEX.exists(), "vector index not present")
class TestScorePlumbingReachesTheSort(unittest.TestCase):
    """The ranking must be decided by the score the formula produced.

    This is the bug described in the module docstring. The tests below record the
    current state rather than asserting the desired one, because fixing it changes
    the reported figures in tables 4.6-4.8 and needs a full benchmark re-run —
    that is the researcher's call, not something to slip in via a test.
    """

    @classmethod
    def setUpClass(cls):
        from evaluate_h2l_proper import EvaluationRunner

        cls.runner = EvaluationRunner()

    def _retrieve(self, arm, top_k=10):
        return self.runner._get_retriever(arm).retrieve(
            CASE, explicit_problems=PROBLEMS, top_k_override=top_k
        )

    @staticmethod
    def _order(results, key):
        return [r.doc.id for r in sorted(results, key=lambda r: -float(getattr(r, key, 0.0)))]

    def test_h2l_scoring_is_computed_on_every_arm(self):
        """The formula runs even where its output is ignored."""
        for arm in PLAIN_RESULT_ARMS + ("h2l-hybrid",):
            with self.subTest(arm=arm):
                results = self._retrieve(arm)
                self.assertTrue(results, f"{arm} returned nothing")
                self.assertTrue(
                    hasattr(results[0], "h2l_final_score"),
                    f"{arm} did not run H2L scoring at all",
                )

    def test_hybrid_arm_ranks_by_the_h2l_score(self):
        """RetrievalResult.final_score is a property over rerank_score, so it works."""
        results = self._retrieve("h2l-hybrid")
        self.assertEqual(
            [r.doc.id for r in results],
            self._order(results, "h2l_final_score"),
            "h2l-hybrid's order does not follow its H2L scores",
        )

    def test_documents_the_arms_where_the_h2l_score_is_ignored(self):
        """Records the defect so a fix is visible as this test failing.

        eval/baselines.py builds results via type('Result', (), {...}) with
        final_score as a plain attribute. _apply_h2l_scoring writes rerank_score,
        the sort reads final_score, so the H2L score never reaches the ranking.
        When the plumbing is fixed, this test fails — at which point delete it and
        assert the correct behaviour instead, after re-running the affected tables.

        The check is that final_score DISAGREES with h2l_final_score, not that the
        resulting order differs. Order is the wrong signal here: h2l-hyde's two
        scorings happen to produce the same ranking on this query even though the
        numbers differ (final 0.887 vs h2l 1.684), so an order-based test would
        report the arm as healthy and hide the defect. Disagreeing scores are the
        defect; a matching order is luck that varies with the query.
        """
        ignoring = []
        for arm in PLAIN_RESULT_ARMS:
            results = self._retrieve(arm)
            if not results:
                continue
            first = results[0]
            h2l_score = getattr(first, "h2l_final_score", None)
            self.assertIsNotNone(h2l_score, f"{arm} did not run H2L scoring at all")
            if abs(float(first.final_score) - float(h2l_score)) > 1e-9:
                ignoring.append(arm)

        self.assertEqual(
            sorted(ignoring),
            sorted(PLAIN_RESULT_ARMS),
            "the set of arms whose final_score ignores their H2L score changed; if "
            "this is a fix, the affected tables (4.6-4.8) must be regenerated and "
            "this test replaced with a positive assertion",
        )

    def test_plain_result_class_is_the_mechanism(self):
        """Pin the cause, not just the symptom, so the fix targets the right place."""
        from h2l.retriever import RetrievalResult

        self.assertIsInstance(
            RetrievalResult.__dict__.get("final_score"),
            property,
            "RetrievalResult.final_score should be a property over rerank_score",
        )

        results = self._retrieve("h2l-bm25", top_k=3)
        self.assertNotIsInstance(
            type(results[0]).__dict__.get("final_score"),
            property,
            "baselines now expose final_score as a property; the bug may be fixed",
        )


if __name__ == "__main__":
    unittest.main()
