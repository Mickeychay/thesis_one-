from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.main import (
    _artifact_input_status,
    _evaluation_progress_summary,
    _evaluation_summary,
    _statistical_artifact_status,
)
from api import main
import json


def test_evaluation_summary_prefers_complete_shared_qrels_to_obsolete_alias():
    summary = _evaluation_summary()

    proper = summary["proper_eval"]
    polarity = summary["polarity_eval"]
    data_sources = summary["data_sources"]

    assert proper["source"].endswith("evaluation_results/proper_eval_current_k15/proper_eval_latest_summary.json")
    assert proper["cases_source"].endswith("evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json")
    assert len(proper["strategies"]) == 12
    relevance = proper["relevance_provenance"]
    assert relevance["judgment_method"] == "automated_keyword_matching"
    assert relevance["denominator_sources"] == ["corpus_qrels"]
    assert relevance["qrels_hash_match"] is True
    assert relevance["artifact_kind"] == "evaluation_run"
    assert relevance["recorded_code_hashes_match"] is True
    assert proper["benchmark_current"] is False
    assert polarity["source"].endswith("evaluation_results/sentence_polarity_latest.json")

    inventory = data_sources["artifact_inventory"]
    assert "history_retention_policy" in inventory
    assert inventory["proper_eval_history_count"] >= 0
    assert inventory["polarity_history_count"] >= 0

    evidence = summary["research_evidence"]
    inference = evidence["retrieval_inference"]["pairs"]
    assert sum(len(comparison["significance"]) for comparison in inference) == 16
    assert all("metrics" not in comparison for comparison in inference)
    assert len(evidence["detection_ablation"]["results"]) == 30
    assert evidence["human_agreement"]["metadata"]["pairs_judged_by_all"] == 100


def _write_run(tmp_path, name, *, strategies, timestamp, cases_timestamp=None, qrels=False):
    folder = tmp_path / name
    folder.mkdir()
    summary_path = folder / "proper_eval_latest_summary.json"
    metadata = {
        "timestamp": timestamp, "status": "complete", "num_cases": 2,
        "problem_source": "detected", "top_k": 15, "strategies": strategies,
        "taxonomy_sha256": "taxonomy", "ground_truth_sha256": "ground-truth", "corpus_sha256": "corpus",
    }
    if qrels:
        qrels_path = folder / "qrels.json"
        qrels_path.write_text('{"qrels": {}}')
        metadata.update(qrels_path=str(qrels_path), qrels_sha256=main._file_sha256(qrels_path), judgment_method="automated_keyword_matching")
    summary = {"metadata": metadata, "aggregates": {strategy: {"MAP": {"mean": 0.5, "n": 2}} for strategy in strategies}}
    summary_path.write_text(json.dumps(summary))
    cases_metadata = dict(metadata)
    if cases_timestamp is not None:
        cases_metadata["timestamp"] = cases_timestamp
    (folder / "proper_eval_latest_cases.json").write_text(json.dumps({
        "metadata": cases_metadata,
        "per_strategy": {strategy: [
            {"case_id": "C2", "metrics": {"MAP": 1.0, "total_relevant_source": "corpus_qrels" if qrels else "retrieved_only"}},
            {"case_id": "C1", "metrics": {"MAP": 0.0, "total_relevant_source": "corpus_qrels" if qrels else "retrieved_only"}},
        ] for strategy in strategies},
    }))
    return summary_path, summary


def test_newer_reduced_or_unpaired_run_cannot_replace_complete_matrix(tmp_path, monkeypatch):
    complete = _write_run(tmp_path, "complete", strategies=sorted(main.VALID_STRATEGIES), timestamp="2026-09-12")
    reduced = _write_run(tmp_path, "reduced", strategies=["bm25_only", "expand-bm25", "h2l-bm25"], timestamp="2026-10-13", qrels=True)
    unpaired = _write_run(tmp_path, "unpaired", strategies=sorted(main.VALID_STRATEGIES), timestamp="2026-10-14", cases_timestamp="2026-09-01", qrels=True)
    monkeypatch.setattr(main, "_proper_summary_candidates", lambda: [complete, reduced, unpaired])
    selected_path, _ = main._preferred_proper_summary()
    assert selected_path == complete[0]


def test_same_case_count_with_different_cohorts_does_not_count_as_complete(tmp_path, monkeypatch):
    complete = _write_run(tmp_path, "complete", strategies=sorted(main.VALID_STRATEGIES), timestamp="2026-09-12")
    inconsistent = _write_run(tmp_path, "inconsistent", strategies=sorted(main.VALID_STRATEGIES), timestamp="2026-10-14", qrels=True)
    cases_path = inconsistent[0].with_name("proper_eval_latest_cases.json")
    cases = json.loads(cases_path.read_text())
    cases["per_strategy"]["h2l-hybrid"][0]["case_id"] = "C3"
    cases_path.write_text(json.dumps(cases))
    monkeypatch.setattr(main, "_proper_summary_candidates", lambda: [complete, inconsistent])
    assert main._preferred_proper_summary()[0] == complete[0]


def test_complete_qrels_run_beats_a_later_retrieved_only_alias(tmp_path, monkeypatch):
    qrels = _write_run(tmp_path, "qrels", strategies=sorted(main.VALID_STRATEGIES), timestamp="2026-09-12", qrels=True)
    alias = _write_run(tmp_path, "alias", strategies=sorted(main.VALID_STRATEGIES), timestamp="2026-09-15")
    monkeypatch.setattr(main, "_proper_summary_candidates", lambda: [qrels, alias])
    assert main._preferred_proper_summary()[0] == qrels[0]


def test_raw_diagnostics_come_from_paired_cases_and_match_case_identifiers(tmp_path):
    summary_path, _ = _write_run(tmp_path, "recorded", strategies=["basic", "h2l-hybrid"], timestamp="2026-09-12")
    raw_path, raw = main._paired_proper_raw(summary_path)
    assert raw_path.name == "proper_eval_latest_cases.json"
    assert raw["basic"]["MAP"] == [0.0, 1.0]
    assert raw["basic"]["__case_keys"] == [("C1", None), ("C2", None)]
    # Change ordering and membership: only the shared case is eligible.
    raw["h2l-hybrid"]["__case_keys"] = [("C2", None), ("C3", None)]
    raw["h2l-hybrid"]["MAP"] = [0.5, 1.0]
    diagnostic = main._pair_case_diagnostics(raw, "basic", "h2l-hybrid")["metrics"][0]
    assert diagnostic["n"] == 1
    assert diagnostic["delta_mean"] == -0.5


def test_missing_companion_has_no_latest_fallback(tmp_path):
    summary = tmp_path / "retrieval_qrels_summary.json"
    summary.write_text('{"metadata": {"timestamp": "2026-09-12"}}')
    assert main._paired_proper_cases(summary) == (None, {})
    assert main._paired_proper_raw(summary) == (None, {})


def test_relevance_provenance_does_not_claim_a_human_judge_from_a_replaced_qrels(tmp_path):
    qrels = tmp_path / "qrels.json"
    qrels.write_text(json.dumps({"metadata": {"judgment_method": "automated_keyword_matching"}, "qrels": {}}))
    expected_hash = main._file_sha256(qrels)
    qrels.write_text(json.dumps({"metadata": {"judgment_method": "human_expert_consensus"}, "qrels": {}}))
    relevance = main._relevance_provenance({"metadata": {"qrels_path": str(qrels), "qrels_sha256": expected_hash}}, {})
    assert relevance["qrels_hash_match"] is False
    assert relevance["judgment_method"] is None
    assert relevance["independent_human_review"] is None


def test_evaluation_progress_summary_has_real_paths():
    progress = _evaluation_progress_summary()

    proper = progress["proper_eval"]
    polarity = progress["sentence_polarity"]

    assert proper["source"].endswith("evaluation_results/proper_eval_progress.json")
    assert polarity["source"].endswith("evaluation_results/sentence_polarity_progress.json")
    assert Path(proper["source"]).name == "proper_eval_progress.json"
    assert Path(polarity["source"]).name == "sentence_polarity_progress.json"


def test_missing_artifact_hashes_are_stale():
    status = _artifact_input_status({}, "taxonomy-current", "ground-truth-current")
    assert status["taxonomy_hash_present"] is False
    assert status["ground_truth_hash_present"] is False
    assert status["current"] is False


def test_statistical_summary_preserves_zero_and_missing_p_values(monkeypatch):
    descriptive = {"Mean": {"basic": 0.5}}
    monkeypatch.setattr(main, "_latest_json", lambda pattern: (None, {
        "zero": {"descriptive_stats": descriptive, "anova": {"p_value": 0.0}},
        "missing": {"descriptive_stats": descriptive, "anova": {}},
        "nonsignificant": {"descriptive_stats": descriptive, "anova": {"p_value": 0.5}},
    }))

    metrics = {metric["id"]: metric["anova"] for metric in main._latest_statistical_summary()["metrics"]}
    assert metrics["zero"]["p_value"] == 0.0
    assert metrics["zero"]["significant"] is True
    assert metrics["missing"]["p_value"] is None
    assert metrics["missing"]["significant"] is None
    assert metrics["nonsignificant"]["significant"] is False


def test_statistical_artifact_requires_current_inputs_source_hash_and_two_sided(tmp_path):
    source = tmp_path / "matrix.json"
    source.write_text("{}", encoding="utf-8")
    from api.main import _file_sha256

    valid = _statistical_artifact_status(
        {
            "source": str(source),
            "source_sha256": _file_sha256(source),
            "taxonomy_sha256": "taxonomy-current",
            "ground_truth_sha256": "ground-truth-current",
            "statistical_test": "paired two-sided Wilcoxon signed-rank",
            "alternative": "two-sided",
        },
        "taxonomy-current",
        "ground-truth-current",
    )
    assert valid["current"] is True

    one_sided = _statistical_artifact_status(
        {
            **{
                "source": str(source),
                "source_sha256": _file_sha256(source),
                "taxonomy_sha256": "taxonomy-current",
                "ground_truth_sha256": "ground-truth-current",
                "statistical_test": "paired Wilcoxon signed-rank",
            },
            "alternative": "greater",
        },
        "taxonomy-current",
        "ground-truth-current",
    )
    assert one_sided["current"] is False


def test_sensitivity_summary_and_rq1_evidence_resolve_current_ablation_artifacts():
    summary = main._evaluation_summary()
    evidence = summary["research_evidence"]
    sensitivity = summary["research_report"]["sensitivity"]

    assert evidence["detection_ablation"]["source"].endswith("evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json")
    assert len(evidence["detection_ablation"]["results"]) == 30
    assert summary["research_report"]["ablation_source"].endswith("evaluation_results/ablation_current/ABLATION_STUDY_REPORT.md")

    assert sensitivity["alpha"]["source"].endswith("evaluation_results/ablation_current/rq2_results.csv")
    assert len(sensitivity["alpha"]["rows"]) == 8
    assert all(row["alpha"] != "" for row in sensitivity["alpha"]["rows"])
    assert sensitivity["alpha"]["best"]["map"] > 0

    assert sensitivity["l2_filtering"]["source"].endswith("evaluation_results/rq1_current/rq1_results.csv")
    assert len(sensitivity["l2_filtering"]["rows"]) == 3
    assert sensitivity["matching_method"]["source"].endswith("evaluation_results/ablation_current/rq3_results.csv")
    assert len(sensitivity["matching_method"]["rows"]) == 3
    assert sensitivity["prior"]["source"].endswith("evaluation_results/ablation_current/rq4_results.csv")
    assert len(sensitivity["prior"]["rows"]) == 2
    assert summary["polarity_eval"]["benchmark_current"] is True
