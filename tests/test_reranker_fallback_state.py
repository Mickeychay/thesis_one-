"""A failed rerank must not mark shared corpus documents on later requests."""

from types import SimpleNamespace

from h2l.retriever import Doc, Reranker


def test_fallback_metadata_belongs_to_the_failed_request_only():
    calls = 0

    def predict(pairs, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("temporary model failure")
        return [0.25, 0.75]

    reranker = Reranker.__new__(Reranker)
    reranker.model = SimpleNamespace(predict=predict)
    reranker.batch_size = 32
    corpus = [Doc(id=i, text=f"Document {i}", meta={"source": "test.pdf"}) for i in range(2)]

    failed = reranker.rerank("query", corpus, top_k=2)
    assert failed[0][0].meta["rerank_fallback"] == "model_predict_failed"
    assert all("rerank_fallback" not in doc.meta for doc in corpus)

    recovered = reranker.rerank("query", corpus, top_k=2)
    assert [doc.id for doc, _ in recovered] == [1, 0]
    assert [score for _, score in recovered] == [0.75, 0.25]
    assert all("rerank_fallback" not in doc.meta for doc, _ in recovered)
    assert failed[0][0].meta["rerank_fallback_error"] == "temporary model failure"


def test_a_successful_retry_removes_stale_fallback_flags_without_mutating_its_input():
    reranker = Reranker.__new__(Reranker)
    reranker.model = SimpleNamespace(predict=lambda *args, **kwargs: [0.5])
    reranker.batch_size = 32
    previous = Doc(id=1, text="Document", meta={
        "source": "test.pdf", "rerank_fallback": "model_predict_failed", "rerank_fallback_error": "old failure",
    })
    [(recovered, score)] = reranker.rerank("query", [previous], top_k=1)
    assert score == 0.5
    assert recovered.meta == {"source": "test.pdf"}
    assert previous.meta["rerank_fallback_error"] == "old failure"
