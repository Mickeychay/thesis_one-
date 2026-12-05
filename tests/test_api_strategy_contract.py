"""Exercise every web strategy without downloading models or opening LLM sockets."""

from copy import deepcopy
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from api import main


@pytest.fixture
def runtime_client(monkeypatch):
    detector_calls = []
    retrieval_calls = []
    metadata = {"l1_count": 0, "l2_count": 0, "l2_ready": True}
    result_flags = {}
    document_metadata = {}

    def detect(case_description, **kwargs):
        detector_calls.append(kwargs)
        return {"problems": [], "filtered_out": [], "metadata": deepcopy(metadata)}

    def retrieve(strategy):
        def run(query, top_k_override, **kwargs):
            retrieval_calls.append((strategy, top_k_override))
            return [SimpleNamespace(
                doc=SimpleNamespace(id=i, text=f"Evidence {i}", meta={"source": "test.pdf", **document_metadata}),
                score=0.0, rerank_score=0.0, final_score=0.0,
                **result_flags,
            ) for i in range(top_k_override)]
        return SimpleNamespace(retrieve=run)

    runtime = SimpleNamespace(
        start=lambda: None,
        payload=lambda: {"status": "ready", "default_strategy": "h2l-hybrid", "models": {}, "l2_ready": True},
        _strategy_dependencies_ready=lambda strategy: (True, []),
        resolve_l2_model=lambda requested: requested or "test-model",
        detector=SimpleNamespace(detect_with_metadata=detect, get_taxonomy=lambda: {}),
        get_retriever=retrieve,
        config=SimpleNamespace(API_EXTRA_POLARITY_FILTER=False, TOP_K=15),
        generation=1,
    )
    monkeypatch.setattr(main, "runtime_manager", runtime)
    monkeypatch.setattr(main, "_evaluation_summary", lambda: {})
    monkeypatch.setattr(main, "_strategy_profile", lambda strategy: {"selected": strategy})
    monkeypatch.setattr(main, "_vector_space", lambda *args: {"status": "unavailable"})
    main._ANALYSIS_CACHE.clear()
    before = set(main.CASE_CACHE)
    yield SimpleNamespace(
        client=TestClient(main.app), metadata=metadata, result_flags=result_flags,
        document_metadata=document_metadata,
        detector_calls=detector_calls, retrieval_calls=retrieval_calls, runtime=runtime,
    )
    main._ANALYSIS_CACHE.clear()
    for case_id in set(main.CASE_CACHE) - before:
        main.CASE_CACHE.pop(case_id, None)
        main.FINALIZED_CASES.pop(case_id, None)


@pytest.mark.parametrize("strategy", sorted(main.VALID_STRATEGIES))
@pytest.mark.parametrize("top_k", [5, 10, 15, 20])
def test_every_strategy_obeys_top_k_and_baseline_l2_boundary(runtime_client, strategy, top_k):
    response = runtime_client.client.post("/analyze", json={
        "case_description": "ข้อความสำหรับตรวจสอบสัญญา API",
        "strategy": strategy, "top_k": top_k, "enable_l2": True,
        "llm_model": "test-model",
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["effective_strategy"] == strategy
    assert data["retrieved_docs_count"] == top_k
    assert data["retrieved_docs"][0]["id"] == 0
    assert data["retrieved_docs"][0]["h2l_final_score"] == 0.0
    assert data["retrieval_trace"]["docs_requested"] == top_k
    assert runtime_client.detector_calls[0]["use_l2"] is strategy.startswith("h2l-")
    assert runtime_client.detector_calls[0]["baseline_mode"] is not strategy.startswith("h2l-")
    assert {call[1] for call in runtime_client.retrieval_calls} == {top_k}
    assert all(row["MAP"] is None for row in data["case_comparison"]["rows"])


def test_l2_degradation_is_visible_and_never_cached(runtime_client):
    runtime_client.metadata.update(l2_attempted=True, l2_degraded=True)
    request = {"case_description": "ข้อความตรวจ L2", "strategy": "h2l-bm25", "enable_l2": True}
    for _ in range(2):
        data = runtime_client.client.post("/analyze", json=request).json()
        assert data["status"] == "degraded"
        assert "L2" in data["degradation_reason"]
        assert data["served_from_cache"] is False
    assert len(runtime_client.detector_calls) == 2
    assert not main._ANALYSIS_CACHE


@pytest.mark.parametrize("strategy", ["hyde", "h2l-hyde"])
def test_hyde_fallback_is_preserved_and_never_cached(runtime_client, strategy):
    runtime_client.result_flags["hyde_generation_fallback"] = True
    request = {"case_description": "ข้อความตรวจ HyDE", "strategy": strategy, "enable_l2": False}
    for _ in range(2):
        data = runtime_client.client.post("/analyze", json=request).json()
        assert data["status"] == "degraded"
        assert "HyDE" in data["degradation_reason"]
        assert data["retrieved_docs"][0]["hyde_generation_fallback"] is True
        assert data["case_comparison"]["status"] == "unavailable"
        assert all(row["errors"] for row in data["case_comparison"]["rows"])
        assert data["served_from_cache"] is False
    assert not main._ANALYSIS_CACHE


def test_failed_l2_request_does_not_erase_degradation_during_deterministic_retry(runtime_client):
    detector = runtime_client.runtime.detector
    deterministic_detect = detector.detect_with_metadata

    def fail_l2(case_description, **kwargs):
        if kwargs.get("use_l2"):
            raise RuntimeError("L2 provider timed out")
        return deterministic_detect(case_description, **kwargs)

    detector.detect_with_metadata = fail_l2
    response = runtime_client.client.post("/analyze", json={
        "case_description": "ข้อความตรวจ retry", "strategy": "h2l-bm25", "enable_l2": True,
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded"
    assert data["detection_info"]["l2_degraded"] is True
    assert data["detection_info"]["l2_error"] == "L2 provider timed out"
    assert data["served_from_cache"] is False
    assert not main._ANALYSIS_CACHE


def test_hyde_fallback_is_reported_even_when_no_documents_are_returned():
    retriever = SimpleNamespace(base_retriever=SimpleNamespace(last_generation_fallback=True))
    assert main._retrieval_runtime_warnings("h2l-hyde", retriever, [])
    assert main._retrieval_runtime_warnings("bm25_only", retriever, []) == []


def test_reranker_fallback_is_visible_and_not_cached(runtime_client):
    runtime_client.document_metadata["rerank_fallback"] = "model_predict_failed"
    response = runtime_client.client.post("/analyze", json={
        "case_description": "ข้อความตรวจ reranker", "strategy": "basic", "enable_l2": False,
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded"
    assert "reranking failed" in data["degradation_reason"]
    assert data["retrieved_docs"][0]["rerank_fallback"] == "model_predict_failed"
    assert data["case_comparison"]["status"] == "unavailable"
    assert not main._ANALYSIS_CACHE


def test_model_and_top_k_changes_do_not_reuse_another_analysis(runtime_client):
    base = {"case_description": "ข้อความเดิม", "strategy": "h2l-bm25", "enable_l2": True, "top_k": 5}
    first = runtime_client.client.post("/analyze", json={**base, "llm_model": "first"}).json()
    second = runtime_client.client.post("/analyze", json={**base, "llm_model": "second"}).json()
    third = runtime_client.client.post("/analyze", json={**base, "llm_model": "second", "top_k": 10}).json()
    fourth = runtime_client.client.post("/analyze", json={**base, "llm_model": "second", "top_k": 10}).json()
    assert [first["served_from_cache"], second["served_from_cache"], third["served_from_cache"], fourth["served_from_cache"]] == [False, False, False, True]
    assert len({item["case_id"] for item in [first, second, third, fourth]}) == 4
    assert [call["l2_model"] for call in runtime_client.detector_calls] == ["first", "second", "second"]


def test_strategy_fallback_cannot_replay_a_nominal_cached_baseline(runtime_client):
    runtime_client.runtime.payload = lambda: {
        "status": "ready", "default_strategy": "bm25_only", "models": {}, "l2_ready": True,
    }
    runtime_client.runtime._strategy_dependencies_ready = lambda strategy: (
        (True, []) if strategy == "bm25_only" else (False, ["vector_index"])
    )
    request = {"case_description": "ข้อความเดิมใน runtime ที่ไม่มี dense", "top_k": 5, "enable_l2": False}
    baseline_response = runtime_client.client.post("/analyze", json={**request, "strategy": "bm25_only"})
    assert baseline_response.status_code == 200
    baseline = baseline_response.json()
    assert baseline["status"] == "ok"
    assert baseline["served_from_cache"] is False
    assert len(main._ANALYSIS_CACHE) == 1

    fallback_response = runtime_client.client.post("/analyze", json={**request, "strategy": "naive_rag"})
    assert fallback_response.status_code == 200
    fallback = fallback_response.json()
    assert fallback["status"] == "degraded"
    assert fallback["requested_strategy"] == "naive_rag"
    assert fallback["effective_strategy"] == "bm25_only"
    assert fallback["strategy_fallback"] is True
    assert fallback["served_from_cache"] is False
    assert len(main._ANALYSIS_CACHE) == 1

    repeated_baseline = runtime_client.client.post("/analyze", json={**request, "strategy": "bm25_only"}).json()
    assert repeated_baseline["status"] == "ok"
    assert repeated_baseline["requested_strategy"] == "bm25_only"
    assert repeated_baseline["served_from_cache"] is True
    assert len(runtime_client.detector_calls) == 2


def test_audit_and_finalization_preserve_expert_additions_in_both_exports(runtime_client):
    analyzed = runtime_client.client.post("/analyze", json={
        "case_description": "ข้อความสำหรับทบทวน", "strategy": "bm25_only", "enable_l2": False,
    }).json()
    case_id = analyzed["case_id"]
    audit_responses = [runtime_client.client.post("/audit/prepare", json={"case_id": case_id}) for _ in range(2)]
    assert all(response.status_code == 200 for response in audit_responses)
    assert len({response.json()["audit_id"] for response in audit_responses}) == 2
    response = runtime_client.client.post("/case/finalize", json={
        "case_id": case_id, "selected_findings": [], "zero_finding_acknowledged": True,
        "expert_override_added": ["MANUAL_1"], "reviewer_note": "ผู้ทบทวนเพิ่มประเด็น",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["export_json"]["expert_override_added"] == ["MANUAL_1"]
    assert data["export_json"]["reviewer_note"] == "ผู้ทบทวนเพิ่มประเด็น"
    assert "Expert-added findings: MANUAL_1" in data["export_markdown"]


def test_deferred_comparison_runs_single_retriever_and_triage_endpoint_uses_fast_lexical(runtime_client):
    deferred_response = runtime_client.client.post("/analyze", json={
        "case_description": "ข้อความทดสอบโหมดรันเร็ว",
        "strategy": "h2l-hybrid",
        "top_k": 10,
        "enable_l2": False,
        "include_comparison": False,
        "include_evaluation_summary": False,
    })
    assert deferred_response.status_code == 200
    deferred = deferred_response.json()
    assert deferred["effective_strategy"] == "h2l-hybrid"
    assert deferred["case_comparison"]["status"] == "deferred"
    assert deferred["case_comparison"]["rows"] == []
    assert deferred["evaluation_summary"] is None
    assert runtime_client.retrieval_calls == [("h2l-hybrid", 10)]

    triage_response = runtime_client.client.post("/analyze/triage", json={
        "case_description": "ข้อความทดสอบ triage ด่วน",
        "top_k": 5,
    })
    assert triage_response.status_code == 200
    triage = triage_response.json()
    assert triage["is_triage_preview"] is True
    assert triage["triage_stage"] == "stage1_l1_lexical_h2l"
    assert triage["effective_strategy"] == "h2l-bm25"
    assert triage["detection_info"]["l2_applied"] is False
    assert runtime_client.detector_calls[-1]["use_l2"] is False
    assert runtime_client.retrieval_calls[-1] == ("h2l-bm25", 5)
