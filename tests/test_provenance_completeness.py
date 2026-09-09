#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Provenance completeness for reported evaluation artifacts.

IEEE reproducibility guidance asks that a reported measurement identify the
artifacts that produced it, precisely enough for a third party to tell whether
their rerun is the same experiment. Two strategies in this benchmark depend on a
generative model — `hyde` writes a hypothetical document, `h2l-*` runs L2
adjudication — and both resolve to ``Config.LOCAL_LLM_MODEL``. Two gaps existed:

1. Run metadata recorded dataset/taxonomy/evaluator hashes but never the LLM, so
   an artifact could not answer "which model produced table 4.6?".
2. ``HyDEBaseline`` sets ``hyde_generation_fallback`` on each result when the LLM
   is unreachable — in which case it retrieves with the raw query and is Naive
   RAG, not HyDE — but the evaluator dropped the flag when building case rows,
   so a finished artifact could not rule that out.

These tests pin both closures. They do not require a live Ollama: the model
probe degrades to an ``error`` field rather than raising, which is itself part of
the contract (an unreachable probe must still leave a record).
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

from eval.provenance import (
    compute_environment,
    library_versions,
    llm_provenance,
    ollama_model_inventory,
    summarize_generation_fallbacks,
)


class TestLlmProvenanceRecord(unittest.TestCase):
    """The generative model must be identified by weights, not just by tag."""

    class _Config:
        USE_LOCAL_LLM = True
        LOCAL_LLM_MODEL = "h2l/typhoon2-8b-instruct:latest"
        LOCAL_LLM_BASE_URL = "http://localhost:11434/v1"
        OPENROUTER_MODEL = "openai/gpt-4o-mini"
        LLM_MAX_TOKENS = 2048
        LLM_TEMPERATURE = 0.2
        LLM_TIMEOUT = 120.0
        LLM_MAX_RETRIES = 2
        L2_VALIDATION_DIRECTIVE = "permissive"
        L2_IMPLICIT_MODE = "discovery"

    def test_record_names_the_effective_model_and_its_consumers(self):
        record = llm_provenance(self._Config())

        self.assertEqual(record["provider"], "local_ollama")
        self.assertEqual(record["effective_model"], "h2l/typhoon2-8b-instruct:latest")
        # Both LLM consumers must be named, because the thesis relies on them
        # being the same model to call the HyDE pair a controlled comparison.
        self.assertEqual(
            record["consumers"]["hyde_query_generation"],
            record["consumers"]["l2_validation"],
        )

    def test_record_captures_the_sampling_settings_that_change_outputs(self):
        record = llm_provenance(self._Config())

        for field in ("llm_max_tokens", "llm_temperature", "llm_timeout", "llm_max_retries"):
            self.assertIsNotNone(record[field], f"{field} must be recorded")

    def test_record_captures_the_l2_policy_switches(self):
        """`permissive` vs `balanced` changes L2's verdicts, so it is provenance."""
        record = llm_provenance(self._Config())

        self.assertIn(record["l2_validation_directive"], ("permissive", "balanced"))
        self.assertIn(record["l2_implicit_mode"], ("off", "covered", "discovery"))

    def test_remote_provider_is_recorded_without_a_digest(self):
        class Remote(self._Config):
            USE_LOCAL_LLM = False

        record = llm_provenance(Remote())

        self.assertEqual(record["provider"], "openrouter")
        self.assertEqual(record["effective_model"], "openai/gpt-4o-mini")
        # Hosted models expose no digest; identity rests on the tag alone and the
        # record must say so rather than implying a verified inventory.
        self.assertIsNone(record["ollama_model_inventory"])

    def test_unreachable_probe_still_leaves_a_record(self):
        """A failed probe must degrade the record, never abort the run."""
        inventory = ollama_model_inventory(
            "http://127.0.0.1:1/v1", ["some-model"], timeout=0.05
        )

        self.assertIn("error", inventory)
        self.assertEqual(inventory["models"], {})


class TestGenerationIntegritySummary(unittest.TestCase):
    """A HyDE column must be provably HyDE, not silently Naive RAG."""

    def test_all_cases_generated_is_reported_as_verified(self):
        summary = summarize_generation_fallbacks(
            {"hyde": [{"hyde_generation_fallback": False} for _ in range(101)]}
        )

        self.assertEqual(summary["hyde"]["integrity"], "verified_all_generated")
        self.assertEqual(summary["hyde"]["generation_fallback_cases"], 0)
        self.assertEqual(summary["hyde"]["flag_recorded_cases"], 101)

    def test_any_fallback_is_reported_as_degraded(self):
        rows = [{"hyde_generation_fallback": i < 3} for i in range(101)]
        summary = summarize_generation_fallbacks({"hyde": rows})

        self.assertEqual(summary["hyde"]["integrity"], "degraded_some_fallback")
        self.assertEqual(summary["hyde"]["generation_fallback_cases"], 3)

    def test_missing_flag_is_reported_as_unverified_not_as_success(self):
        """The distinction that matters: absence of evidence is not evidence."""
        summary = summarize_generation_fallbacks({"hyde": [{} for _ in range(101)]})

        self.assertEqual(summary["hyde"]["integrity"], "unverified_flag_absent")
        self.assertIsNone(summary["hyde"]["generation_fallback_cases"])

    def test_non_generative_strategies_are_not_flagged(self):
        summary = summarize_generation_fallbacks({"bm25_only": [{} for _ in range(101)]})

        self.assertNotIn("bm25_only", summary)


class TestComputeEnvironmentRecordsWhatChangesNumbers(unittest.TestCase):
    """Device placement and library versions are part of the experiment.

    h2l/retriever.py forces the CrossEncoder onto CPU when DEVICE is ``mps`` to
    avoid Metal driver deadlocks, so the embedder and the reranker can sit on
    different devices in one run and a CUDA rerun is not bit-comparable.
    requirements.txt pins only lower bounds with no lockfile, so the resolved
    versions of torch / sentence-transformers / rank-bm25 / lancedb are equally
    load-bearing. Neither was recorded in any artifact before this.
    """

    class _Config:
        DEVICE = "mps"
        EMBEDDING_MODEL = "intfloat/multilingual-e5-base"
        RERANK_MODEL = "BAAI/bge-reranker-v2-m3"

    def test_mps_config_records_the_cpu_reranker_split(self):
        environment = compute_environment(self._Config())

        self.assertEqual(environment["embedding_device"], "mps")
        self.assertEqual(environment["rerank_device"], "cpu")
        self.assertTrue(
            environment["devices_differ"],
            "the mps/cpu split must be visible in the artifact, not inferred from code",
        )

    def test_cuda_config_keeps_both_devices_together(self):
        class Cuda(self._Config):
            DEVICE = "cuda"

        environment = compute_environment(Cuda())

        self.assertEqual(environment["rerank_device"], "cuda")
        self.assertFalse(environment["devices_differ"])

    def test_numerics_affecting_libraries_are_resolved(self):
        versions = library_versions()

        # These four can change a ranking without any code edit here.
        for package in ("torch", "sentence-transformers", "rank-bm25", "lancedb"):
            self.assertIn(package, versions)
            self.assertIsNotNone(
                versions[package], f"{package} version could not be resolved"
            )

    def test_platform_and_python_are_recorded(self):
        environment = compute_environment(self._Config())

        self.assertTrue(environment["platform"])
        self.assertTrue(environment["python"])

    def test_missing_config_attributes_do_not_raise(self):
        """A partially-populated config must degrade, not abort a run."""
        environment = compute_environment(object())

        self.assertIsNone(environment["embedding_device"])
        self.assertFalse(environment["devices_differ"])


class TestEvaluatorEmitsCompleteProvenance(unittest.TestCase):
    """The metadata builder must carry every field a rerun would need."""

    @classmethod
    def setUpClass(cls):
        from eval.evaluate_h2l_proper import build_results_payload

        cls.payload = build_results_payload(
            cases=[{"case_id": f"c{i}"} for i in range(5)],
            strategies=["bm25_only", "hyde", "h2l-hyde"],
            top_k=15,
            problem_source="detected",
            per_strategy={
                "bm25_only": [{} for _ in range(5)],
                "hyde": [{"hyde_generation_fallback": False} for _ in range(5)],
                "h2l-hyde": [{"hyde_generation_fallback": False} for _ in range(5)],
            },
            aggregates={"bm25_only": {}, "hyde": {}, "h2l-hyde": {}},
            ground_truth_path=str(ROOT / "data/expanded_ground_truth.json"),
            taxonomy_path=str(ROOT / "data/problem_codes.json"),
        )
        cls.metadata = cls.payload["metadata"]

    def test_dataset_and_code_hashes_are_present(self):
        for field in (
            "ground_truth_sha256",
            "taxonomy_sha256",
            "evaluation_code_sha256",
            "baselines_code_sha256",
            "h2l_core_sha256",
            "detector_code_sha256",
            "retriever_code_sha256",
        ):
            self.assertTrue(self.metadata.get(field), f"{field} missing from metadata")

    def test_ranking_models_are_named(self):
        """The encoders decide the ranking, so they belong in provenance."""
        self.assertTrue(self.metadata.get("embedding_model"))
        self.assertTrue(self.metadata.get("rerank_model"))
        self.assertIsNotNone(self.metadata.get("use_rerank"))

    def test_llm_identity_is_recorded(self):
        llm = self.metadata.get("llm")
        self.assertIsInstance(llm, dict, "LLM provenance missing from metadata")
        self.assertTrue(llm.get("effective_model"))

    def test_compute_environment_is_recorded(self):
        """Device placement and library versions must reach the artifact."""
        environment = self.metadata.get("environment")
        self.assertIsInstance(environment, dict, "environment missing from metadata")
        self.assertIn("rerank_device", environment)
        self.assertIn("libraries", environment)
        self.assertTrue(environment["libraries"].get("torch"))

    def test_generation_integrity_is_recorded_for_llm_strategies(self):
        integrity = self.metadata.get("generation_integrity")
        self.assertIsInstance(integrity, dict)
        self.assertIn("hyde", integrity)
        self.assertEqual(integrity["hyde"]["integrity"], "verified_all_generated")

    def test_payload_is_json_serialisable(self):
        """Provenance that cannot be written to the artifact is not provenance."""
        json.dumps(self.payload, ensure_ascii=False, default=str)


class TestReportedArtifactLimitationIsDisclosed(unittest.TestCase):
    """The already-published run predates these fields; the chapter must say so.

    Tables 4.6-4.8 come from an artifact written before the LLM identity and
    generation-integrity fields existed. Rather than restate those numbers as
    fully traceable, chapter 4 has to disclose the gap until the benchmark is
    rerun with the instrumented evaluator.
    """

    def test_chapter4_discloses_the_provenance_gap_of_the_reported_run(self):
        chapter = (ROOT / "md_report/chapters/ch4_results.md").read_text(encoding="utf-8")

        self.assertIn("generation_integrity", chapter)
        self.assertIn("typhoon2-8b-instruct", chapter)

    def test_reported_artifact_is_correctly_diagnosed_as_unverified(self):
        artifact = ROOT / "evaluation_results/proper_eval_latest_cases.json"
        if not artifact.exists():
            self.skipTest("reported artifact not present")
        payload = json.loads(artifact.read_text(encoding="utf-8"))

        summary = summarize_generation_fallbacks(payload.get("per_strategy", {}))
        # If this ever reports "verified", the benchmark has been rerun and the
        # chapter's disclosure should be updated to match.
        for strategy in ("hyde", "h2l-hyde"):
            if strategy in summary:
                self.assertEqual(
                    summary[strategy]["integrity"],
                    "unverified_flag_absent",
                    f"{strategy} integrity changed; update chapter 4 disclosure",
                )


if __name__ == "__main__":
    unittest.main()
