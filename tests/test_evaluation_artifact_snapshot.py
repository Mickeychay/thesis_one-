import json

import pytest
from fastapi import HTTPException

from api import main


def _snapshot(tmp_path):
    summary_path = tmp_path / "proper_eval_latest_summary.json"
    cases_path = tmp_path / "proper_eval_latest_cases.json"
    metadata = {"timestamp": "2026-10-13T00:00:00Z", "num_cases": 1, "top_k": 15}
    summary = {"metadata": metadata, "aggregates": {"basic": {"MAP": {"mean": 0.1, "n": 1}}}}
    cases = {"metadata": metadata, "per_strategy": {"basic": [{"case_id": "C1", "metrics": {"MAP": 0.1}}]}}
    summary_path.write_text(json.dumps(summary))
    cases_path.write_text(json.dumps(cases))
    selected = {
        "benchmark": {"source": str(summary_path), "rows": []},
        "proper_eval": {
            "content_fingerprint": main._evaluation_content_fingerprint(summary),
            "cases_sha256": main._file_sha256(cases_path),
        },
    }
    return summary_path, cases_path, cases, selected


@pytest.mark.parametrize("replacement", ["changed_scores", "deleted"])
def test_dashboard_rejects_same_metadata_companion_replaced_after_selection(tmp_path, monkeypatch, replacement):
    _, cases_path, cases, selected = _snapshot(tmp_path)
    if replacement == "changed_scores":
        cases["per_strategy"]["basic"][0]["metrics"]["MAP"] = 0.9
        cases_path.write_text(json.dumps(cases))
    else:
        cases_path.unlink()
    monkeypatch.setattr(main, "_evaluation_summary", lambda: selected)

    with pytest.raises(HTTPException) as failure:
        main.retrieve_evaluation_artifacts()
    assert failure.value.status_code == 409


def test_dashboard_rejects_summary_deleted_after_selection(tmp_path, monkeypatch):
    summary_path, _, _, selected = _snapshot(tmp_path)
    summary_path.unlink()
    monkeypatch.setattr(main, "_evaluation_summary", lambda: selected)

    with pytest.raises(HTTPException) as failure:
        main.retrieve_evaluation_artifacts()
    assert failure.value.status_code == 409


@pytest.mark.parametrize("source", ["summary", "cases"])
def test_dashboard_rejects_file_replaced_after_observations_were_read(tmp_path, monkeypatch, source):
    summary_path, cases_path, _, selected = _snapshot(tmp_path)
    monkeypatch.setattr(main, "_evaluation_summary", lambda: selected)
    original_provenance = main._relevance_provenance

    def replace_after_read(proper, cases):
        provenance = original_provenance(proper, cases)
        path = summary_path if source == "summary" else cases_path
        content = json.loads(path.read_text())
        if source == "summary":
            content["aggregates"]["basic"]["MAP"]["mean"] = 0.9
        else:
            content["per_strategy"]["basic"][0]["metrics"]["MAP"] = 0.9
        path.write_text(json.dumps(content))
        return provenance

    monkeypatch.setattr(main, "_relevance_provenance", replace_after_read)
    with pytest.raises(HTTPException) as failure:
        main.retrieve_evaluation_artifacts()
    assert failure.value.status_code == 409


def test_dashboard_rejects_hashed_source_replaced_before_request_completes(tmp_path, monkeypatch):
    _, _, _, selected = _snapshot(tmp_path)
    qrels = tmp_path / "qrels.json"
    qrels.write_text('{"judgments": 1}')
    monkeypatch.setattr(main, "_evaluation_summary", lambda: selected)
    original_provenance = main._relevance_provenance

    def replace_after_hash(proper, cases):
        provenance = original_provenance(proper, cases)
        main._file_sha256(qrels)
        qrels.write_text('{"judgments": 2}')
        return provenance

    monkeypatch.setattr(main, "_relevance_provenance", replace_after_hash)
    with pytest.raises(HTTPException) as failure:
        main.retrieve_evaluation_artifacts()
    assert failure.value.status_code == 409


def test_summary_rejects_case_replacement_between_raw_and_companion_reads(tmp_path, monkeypatch):
    summary_path, cases_path, cases, _ = _snapshot(tmp_path)
    monkeypatch.setattr(main, "_proper_summary_candidate_paths", lambda: [summary_path])
    original_raw = main._paired_proper_raw
    replaced = False

    def replace_after_raw(path):
        nonlocal replaced
        raw = original_raw(path)
        if not replaced:
            cases["per_strategy"]["basic"][0]["metrics"]["MAP"] = 0.9
            cases_path.write_text(json.dumps(cases))
            replaced = True
        return raw

    monkeypatch.setattr(main, "_paired_proper_raw", replace_after_raw)
    with pytest.raises(HTTPException) as failure:
        main._evaluation_summary()
    assert failure.value.status_code == 409
