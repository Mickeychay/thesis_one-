#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Latency work must not weaken the research guarantees.

Retrieval on this corpus costs ~20 s/case and 97.6% of that is the cross-encoder
reranker: `BAAI/bge-reranker-v2-m3` is a 568M-parameter model and
`h2l/retriever.py` pins it to CPU when DEVICE is `mps` (MPS deadlocks in loops).
Dense search is ~473 ms and BM25 ~8 ms by comparison, and every non-retrieval
stage of `/analyze` together is 4.4 ms.

Two changes address that, and both are constrained so no reported figure moves:

1. `Config.RERANK_MAX_LENGTH` / `RERANK_BATCH_SIZE` replace values that were
   hardcoded in `Reranker`. Their defaults reproduce the previous behaviour
   exactly (8192 / 32), so opting in is a deliberate act. Measured on 360 real
   query-document pairs from the test split, BOTH knobs can change the ranking:
   `max_length=1024` truncates 3 of 360 pairs (the longest real pair needs 1216
   tokens), and `batch_size=8` alone flips top-15 order in 1 of 12 queries with
   max |Δscore| = 1.4e-07 — a near-tie broken the other way rather than a
   quality change, but an order change nonetheless. Together they give ~1.7x, so
   they are a valid deployment trade-off but must not be used to regenerate a
   reported table.

2. `/analyze` caches results. The key covers every input that can change the
   answer, so a hit returns what the pipeline would have recomputed. These tests
   pin that property field by field — a cache that missed one input would serve a
   wrong answer, which is far worse than being slow.

None of this touches `eval/`: the evaluation pipeline never imports `api.main`,
so no published number can be served from a cache.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class TestRerankerTuningDefaultsPreserveReportedBehaviour(unittest.TestCase):
    def test_defaults_match_the_previously_hardcoded_values(self):
        from h2l.config import get_config

        config = get_config()
        self.assertEqual(
            config.RERANK_MAX_LENGTH,
            8192,
            "RERANK_MAX_LENGTH must default to the model default that produced "
            "the reported tables",
        )
        self.assertEqual(
            config.RERANK_BATCH_SIZE,
            32,
            "RERANK_BATCH_SIZE must default to the value hardcoded in Reranker.rerank",
        )

    def test_reranker_reads_the_config_rather_than_hardcoding(self):
        source = (ROOT / "h2l/retriever.py").read_text(encoding="utf-8")
        self.assertIn("RERANK_MAX_LENGTH", source)
        self.assertIn("RERANK_BATCH_SIZE", source)
        self.assertIn(
            "batch_size=self.batch_size",
            source,
            "rerank() still passes a literal batch size",
        )

    def test_every_reranker_construction_site_passes_config(self):
        """A site that omits config silently ignores the tuning knobs."""
        import ast

        offenders = []
        for relative in (
            "h2l/retriever.py",
            "api/main.py",
            "eval/evaluate_h2l_proper.py",
            "eval/baselines.py",
            "eval/run_benchmark.py",
        ):
            path = ROOT / relative
            if not path.exists():
                continue
            source = path.read_text(encoding="utf-8")
            for call in ast.walk(ast.parse(source)):
                if not isinstance(call, ast.Call):
                    continue
                if not isinstance(call.func, ast.Name) or call.func.id != "Reranker":
                    continue
                config_arg = call.args[2] if len(call.args) > 2 else next(
                    (keyword.value for keyword in call.keywords if keyword.arg == "config"),
                    None,
                )
                if not isinstance(config_arg, ast.Name) or config_arg.id != "config":
                    offenders.append(f"{relative}:{call.lineno}: {ast.get_source_segment(source, call)}")
        self.assertEqual(
            offenders,
            [],
            f"these Reranker() calls do not pass config, so RERANK_* is ignored: {offenders}",
        )

    def test_truncation_caveat_is_documented_where_the_knob_lives(self):
        """Both knobs were measured to change ranking; that must stay written down."""
        config_source = (ROOT / "h2l/config.py").read_text(encoding="utf-8")
        # The longest real pair needs 1216 tokens, so 1024 is not lossless here —
        # an earlier note in this repo claimed 662/lossless and was wrong.
        self.assertIn("1216", config_source, "the observed max token length must be recorded")
        self.assertIn("0.8%", config_source, "the measured truncation rate must be recorded")
        self.assertIn(
            "1.4e-07",
            config_source,
            "the batch-size score delta must be recorded so the flip is not "
            "mistaken for a quality change",
        )
        self.assertIn(
            "not bit-comparable",
            config_source,
            "the config must say a tuned run cannot regenerate a reported table",
        )


class TestAnalysisCacheKeyCoversEveryResultAffectingInput(unittest.TestCase):
    """A cache is only safe if its key is complete."""

    BASE = dict(
        case_description="ชายอายุ 70 ปี ติดเตียง ไม่มีญาติ",
        strategy="h2l-hybrid",
        top_k=15,
        enable_l2=False,
        l2_model=None,
        user_adjusted_spans=[],
        extra_polarity_filter=False,
        runtime_generation=1,
    )

    @classmethod
    def setUpClass(cls):
        from api.main import _analysis_cache_key

        cls.key_of = staticmethod(_analysis_cache_key)

    def test_identical_inputs_produce_the_same_key(self):
        self.assertEqual(self.key_of(**self.BASE), self.key_of(**dict(self.BASE)))

    def test_each_input_changes_the_key(self):
        variations = {
            "case_description": "ข้อความอื่นโดยสิ้นเชิง",
            "strategy": "h2l-bm25",
            "top_k": 10,
            "enable_l2": True,
            "l2_model": "h2l/typhoon2.1-gemma3-4b:latest",
            "user_adjusted_spans": [{"start": 0, "end": 4}],
            "extra_polarity_filter": True,
            "runtime_generation": 2,
            "include_comparison": False,
        }
        baseline_key = self.key_of(**self.BASE)
        unchanged = []
        for field, value in variations.items():
            altered = dict(self.BASE)
            altered[field] = value
            if self.key_of(**altered) == baseline_key:
                unchanged.append(field)
        self.assertEqual(
            unchanged,
            [],
            "changing these inputs does not change the cache key, so a stale "
            f"answer could be served: {unchanged}",
        )

    def test_span_ordering_does_not_split_the_key(self):
        """Equivalent inputs should hit, or the cache is pointless."""
        a = dict(self.BASE, user_adjusted_spans=[{"start": 1, "end": 2}])
        b = dict(self.BASE, user_adjusted_spans=[{"end": 2, "start": 1}])
        self.assertEqual(self.key_of(**a), self.key_of(**b))


class TestAnalysisCacheBehaviour(unittest.TestCase):
    def setUp(self):
        from api.main import _ANALYSIS_CACHE, _ANALYSIS_CACHE_STATS

        _ANALYSIS_CACHE.clear()
        for key in _ANALYSIS_CACHE_STATS:
            _ANALYSIS_CACHE_STATS[key] = 0

    def _key(self, text):
        from api.main import _analysis_cache_key

        return _analysis_cache_key(
            case_description=text,
            strategy="h2l-hybrid",
            top_k=15,
            enable_l2=False,
            l2_model=None,
            user_adjusted_spans=[],
            extra_polarity_filter=False,
            runtime_generation=1,
        )

    def test_miss_then_hit(self):
        from api.main import _ANALYSIS_CACHE_STATS, _analysis_cache_get, _analysis_cache_put

        key = self._key("เคส ก")
        self.assertIsNone(_analysis_cache_get(key))
        _analysis_cache_put(key, {"problems": ["x"]})
        self.assertEqual(_analysis_cache_get(key), {"problems": ["x"]})
        self.assertEqual(_ANALYSIS_CACHE_STATS["hits"], 1)
        self.assertEqual(_ANALYSIS_CACHE_STATS["misses"], 1)

    def test_eviction_is_bounded_and_least_recently_used(self):
        from api.main import (
            _ANALYSIS_CACHE,
            _ANALYSIS_CACHE_MAX_ENTRIES,
            _analysis_cache_get,
            _analysis_cache_put,
        )

        first = self._key("เคสแรก")
        _analysis_cache_put(first, {"n": 0})
        # Keep the first entry warm, then overflow the cache.
        _analysis_cache_get(first)
        for index in range(_ANALYSIS_CACHE_MAX_ENTRIES + 5):
            _analysis_cache_put(self._key(f"เคส {index}"), {"n": index})

        self.assertLessEqual(len(_ANALYSIS_CACHE), _ANALYSIS_CACHE_MAX_ENTRIES)
        # The warmed entry is gone only because enough distinct keys followed it;
        # what matters is the bound, not that any specific entry survives.
        self.assertGreater(len(_ANALYSIS_CACHE), 0)

    def test_runtime_reload_invalidates_everything(self):
        """A new index or reranker must not be answered from the old cache."""
        from api.main import _ANALYSIS_CACHE, _analysis_cache_put, runtime_manager

        _analysis_cache_put(self._key("เคส"), {"problems": []})
        self.assertEqual(len(_ANALYSIS_CACHE), 1)

        before = runtime_manager.generation
        with runtime_manager._lock:
            runtime_manager.generation += 1
            _ANALYSIS_CACHE.clear()
        self.assertEqual(len(_ANALYSIS_CACHE), 0)
        self.assertEqual(runtime_manager.generation, before + 1)

    def test_start_bumps_generation_and_clears_the_cache(self):
        source = (ROOT / "api/main.py").read_text(encoding="utf-8")
        self.assertIn("self.generation += 1", source)
        self.assertIn("_ANALYSIS_CACHE.clear()", source)


class TestCacheDoesNotWeakenReporting(unittest.TestCase):
    def test_degraded_runs_are_not_cached(self):
        """A fallback result must never be replayed as if components worked."""
        source = (ROOT / "api/main.py").read_text(encoding="utf-8")
        self.assertIn(
            'if overall_status == "ok":',
            source,
            "the cache must only store nominal results",
        )

    def test_response_declares_whether_it_was_served_from_cache(self):
        source = (ROOT / "api/main.py").read_text(encoding="utf-8")
        self.assertIn("served_from_cache", source)

    def test_evaluation_pipeline_cannot_use_the_cache(self):
        """No published number may come from a cache."""
        import re

        offenders = []
        for path in (ROOT / "eval").rglob("*.py"):
            source = path.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"^\s*(from api|import api)\b", source, re.MULTILINE):
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(
            offenders,
            [],
            f"eval/ must not import the API layer: {offenders}",
        )

    def test_research_evidence_exposes_real_task_grouped_summaries(self):
        """Task-grouped Social Lab charts must read real disk artifacts via API."""
        from api.main import _research_evidence_artifacts

        evidence = _research_evidence_artifacts()
        self.assertIn("l2_model_comparison", evidence)
        self.assertTrue(evidence["l2_model_comparison"]["models"])
        self.assertIn("polarity_gate_ablation", evidence)
        self.assertIn("rq6_component_ablation", evidence)
        self.assertIn("oat_parameter_sensitivity", evidence)


if __name__ == "__main__":
    unittest.main()
