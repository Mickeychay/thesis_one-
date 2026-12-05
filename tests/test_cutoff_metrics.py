from h2l.retriever import Doc, RetrievalResult


class _DummyRetriever:
    def __init__(self, results):
        self._results = results

    def retrieve(self, query_text, top_k_override=None):
        limit = top_k_override if top_k_override is not None else len(self._results)
        return self._results[:limit]


def test_cutoff_values_for_top_k():
    from eval.evaluate_h2l_proper import cutoff_values_for_top_k

    assert cutoff_values_for_top_k(None) == [3, 5, 10]
    assert cutoff_values_for_top_k(3) == [3]
    assert cutoff_values_for_top_k(5) == [3, 5]
    assert cutoff_values_for_top_k(10) == [3, 5, 10]
    assert cutoff_values_for_top_k(15) == [3, 5, 10, 15]
    assert cutoff_values_for_top_k(20) == [3, 5, 10, 15, 20]


def test_evaluate_single_query_records_at15_metrics_for_top_k_15():
    from eval.evaluate_h2l_proper import EvaluationRunner

    runner = EvaluationRunner(config=object(), taxonomy_path="data/problem_codes.json")
    docs = [
        RetrievalResult(
            doc=Doc(
                id=idx,
                text=f"Clinical guideline document {idx}",
                meta={
                    "chunk_id": f"chunk_{idx:02d}",
                    "title": f"Guideline {idx}",
                    "source": "test_source",
                    "doc_type": "law",
                },
            ),
            score=1.0 - idx * 0.01,
        )
        for idx in range(1, 16)
    ]
    runner._retrievers["bm25_only"] = _DummyRetriever(docs)

    case_qrels = {"chunk_01": 2, "chunk_12": 1, "chunk_15": 2}
    result = runner.evaluate_single_query(
        strategy_name="bm25_only",
        query_text="ทดสอบการประเมินที่ top_k=15",
        expected_problems=[{"code": "Z63.0"}],
        top_k=15,
        problem_source="gold",
        case_qrels=case_qrels,
        detected_problems=[{"code": "Z63.0"}],
    )

    metrics = result["metrics"]
    for metric_name in ("nDCG@15", "P@15", "R@15", "F1@15", "DCG@15", "IDCG@15"):
        assert metric_name in metrics
        assert metrics[metric_name] > 0.0
    assert metrics["R@15"] > metrics["R@10"]
    assert metrics["nDCG@15"] > metrics["nDCG@10"]
    assert len(result["doc_details"]) == 15


def test_api_evaluation_payloads_expose_at15_metrics():
    from api.main import _evaluation_summary, retrieve_evaluation_artifacts

    artifacts = retrieve_evaluation_artifacts()
    data = artifacts["data"]
    assert "h2l-hybrid" in data["aggregates"]
    assert "nDCG@15" in data["aggregates"]["h2l-hybrid"]
    assert data["aggregates"]["h2l-hybrid"]["nDCG@15"]["mean"] > 0.0

    for pair in data["comparison_pairs"]:
        for key in (
            "base_ndcg_at_15",
            "h2l_ndcg_at_15",
            "base_p_at_15",
            "h2l_p_at_15",
            "base_r_at_15",
            "h2l_r_at_15",
            "base_f1_at_15",
            "h2l_f1_at_15",
        ):
            assert pair[key] is not None

    summary = _evaluation_summary()
    for pair in summary["benchmark"]["comparison_pairs"]:
        assert pair["base_ndcg_at_15"] is not None
        assert pair["h2l_ndcg_at_15"] is not None
