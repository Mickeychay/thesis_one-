"""Dashboard routes and data must resolve to observed evaluation artifacts."""

import json

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from api import main


def test_visualization_bookmarks_redirect_to_the_live_dashboard():
    client = TestClient(main.app)
    for path in ("/viz", "/viz/", "/visualize", "/visualize/"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code in {302, 307}
        assert response.headers["location"] == "/#/visualizations"


def _artifacts(tmp_path, monkeypatch, cases_metadata=None):
    metadata = {"timestamp": "2026-10-13T00:00:00Z", "num_cases": 1, "top_k": 15}
    summary_path = tmp_path / "proper_eval_latest_summary.json"
    cases_path = tmp_path / "proper_eval_latest_cases.json"
    summary_path.write_text(json.dumps({
        "metadata": metadata,
        "aggregates": {"basic": {"MAP": {"mean": 0.0, "n": 1}}},
    }))
    cases_path.write_text(json.dumps({
        "metadata": cases_metadata if cases_metadata is not None else metadata,
        "per_strategy": {"basic": [{
            "case_id": "C1", "category": "social", "complexity": "simple",
            "metrics": {"MAP": 0.0, "MRR": None},
            "doc_details": [{"text": "sensitive narrative"}],
        }]},
    }))
    monkeypatch.setattr(main, "_evaluation_summary", lambda: {
        "benchmark": {"source": str(summary_path), "rows": [{"strategy": "basic", "map": 0.0}]},
        "polarity_eval": {"source": "polarity.json", "accuracy": 0.75, "f1_score": 0.8},
        "data_sources": {"freshness": {"benchmark_current": False}},
    })
    return metadata, cases_path


def test_dashboard_returns_paired_observations_without_inventing_missing_metrics(tmp_path, monkeypatch):
    metadata, cases_path = _artifacts(tmp_path, monkeypatch)
    data = main.retrieve_evaluation_artifacts()["data"]
    assert data["aggregates"]["basic"]["MAP"]["mean"] == 0.0
    row = data["per_strategy"]["basic"][0]
    assert row["case_id"] == "C1"
    assert row["metrics"]["MAP"] == 0.0
    assert row["metrics"]["MRR"] is None
    assert "doc_details" not in row
    assert data["metadata"]["timestamp"] == metadata["timestamp"]
    assert data["metadata"]["cases_source"] == str(cases_path)
    assert data["polarity_metrics"]["accuracy"] == 0.75
    assert data["polarity_metrics"]["precision"] is None
    assert data["freshness"]["benchmark_current"] is False


def test_dashboard_does_not_join_cases_from_a_different_run(tmp_path, monkeypatch):
    _artifacts(tmp_path, monkeypatch, cases_metadata={"timestamp": "2026-09-01"})
    data = main.retrieve_evaluation_artifacts()["data"]
    assert data["per_strategy"] == {}
    assert data["metadata"]["cases_source"] is None
    assert data["warnings"]


@pytest.mark.parametrize("changed_metadata", [
    {"timestamp": "2026-10-12T00:00:00Z"},
    {"timestamp": "2026-10-13T00:00:00Z", "taxonomy_sha256": "older-taxonomy"},
])
def test_dashboard_rejects_an_artifact_replaced_after_summary_read(tmp_path, monkeypatch, changed_metadata):
    _artifacts(tmp_path, monkeypatch)
    original_summary = main._evaluation_summary()
    original_summary["proper_eval"] = {"timestamp": changed_metadata["timestamp"]}
    if "taxonomy_sha256" in changed_metadata:
        original_summary["data_sources"]["freshness"]["artifact_taxonomy_sha256"] = changed_metadata["taxonomy_sha256"]
    monkeypatch.setattr(main, "_evaluation_summary", lambda: original_summary)
    with pytest.raises(HTTPException) as failure:
        main.retrieve_evaluation_artifacts()
    assert failure.value.status_code == 409
    assert "Reload" in failure.value.detail


def test_dashboard_rejects_changed_scores_even_if_run_metadata_was_reused(tmp_path, monkeypatch):
    _artifacts(tmp_path, monkeypatch)
    original_summary = main._evaluation_summary()
    path = main.Path(original_summary["benchmark"]["source"])
    recorded = json.loads(path.read_text())
    original_summary["proper_eval"] = {"content_fingerprint": main._evaluation_content_fingerprint(recorded)}
    recorded["aggregates"]["basic"]["MAP"]["mean"] = 0.8
    path.write_text(json.dumps(recorded))
    monkeypatch.setattr(main, "_evaluation_summary", lambda: original_summary)
    with pytest.raises(HTTPException) as failure:
        main.retrieve_evaluation_artifacts()
    assert failure.value.status_code == 409


def test_dashboard_labels_automated_corpus_qrels_and_historical_gold_conflicts():
    data = main.retrieve_evaluation_artifacts()["data"]
    relevance = data["relevance_provenance"]
    assert data["metadata"]["benchmark_source"].endswith("retrieval_qrels_derived_20260912/retrieval_qrels_summary.json")
    assert len(data["aggregates"]) == 12
    assert sum(len(rows) for rows in data["per_strategy"].values()) == 12 * 101
    assert relevance["judgment_method"] == "automated_keyword_matching"
    assert relevance["independent_human_review"] is None
    assert relevance["evaluation_unit"] == "chunk"
    assert relevance["num_corpus_chunks"] == 896
    assert relevance["denominator_sources"] == ["corpus_qrels"]
    assert relevance["qrels_hash_match"] is True
    assert {row["case_id"] for row in relevance["ground_truth_code_conflicts"]} == {"MENTAL_008", "MENTAL_008_PAR_01"}
    assert data["metric_contract"]["precision_denominator"] == "min(k, returned_document_count)"
    assert any("human judgment" in warning for warning in data["warnings"])
    assert any("F91" in warning for warning in data["warnings"])
    assert data["freshness"]["benchmark_current"] is False
