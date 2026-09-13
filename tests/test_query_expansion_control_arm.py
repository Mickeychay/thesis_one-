"""Offline regression checks for the three-arm retrieval comparison."""

from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from eval.baselines import BM25OnlyBaseline, HyDEBaseline, NaiveRAGBaseline
from eval.evaluate_h2l_proper import QueryExpansionOnlyWrapper, STRATEGY_CONFIGS
from h2l.core import H2LConfigV3, H2LUnifiedRetriever, expand_query_with_problems
from h2l.retriever import Doc, RetrievalResult


CASE = "ผู้ป่วยมะเร็งตับต้องการความช่วยเหลือ"
PROBLEMS = [{
    "code": "C22", "name": "มะเร็งตับ", "severity": 4, "confidence": 0.9,
    "keywords": ["มะเร็ง", "ตับ", "ระยะท้าย"],
}]


class FakeEmbedder:
    def __init__(self):
        self.calls = []

    def encode(self, texts, **kwargs):
        self.calls.append(list(texts))
        return np.array([[1., 0.] if "มะเร็ง" in text else [0., 1.] for text in texts])


class FakeSearch:
    def __init__(self, embedder=None):
        self.embedder = embedder
        self.queries = []

    def search(self, query, top_k):
        self.queries.append(query)
        return [(1, 0.90), (2, 0.89)][:top_k]


@pytest.fixture
def shared():
    documents = [Doc(1, "การจัดเอกสารทั่วไป", {}), Doc(2, "มะเร็ง ตับ ระยะท้าย", {})]
    return {
        "all_docs": documents,
        "doc_map": {doc.id: doc for doc in documents},
        "dense_retriever": FakeSearch(FakeEmbedder()),
        "lexical_retriever": FakeSearch(),
    }


@pytest.mark.parametrize("base_kind", ["bm25_only", "naive_rag", "hyde", "hybrid"])
def test_production_scoring_changes_scores_and_swaps_ranking(base_kind, shared):
    config = SimpleNamespace(USE_LOCAL_LLM=True, LOCAL_LLM_MODEL="h2l/typhoon2-8b-instruct:latest")
    if base_kind == "hybrid":
        base = SimpleNamespace(
            dense_retriever=shared["dense_retriever"],
            retrieve=lambda query, top_k_override: [
                RetrievalResult(shared["doc_map"][doc_id], score, score)
                for doc_id, score in shared["dense_retriever"].search(query, top_k_override)
            ],
        )
        with patch.object(H2LUnifiedRetriever, "_init_base_retriever", return_value=base):
            retriever = H2LUnifiedRetriever(config, shared_components=shared, base_strategy=base_kind)
    else:
        with patch("openai.OpenAI"):
            retriever = H2LUnifiedRetriever(config, shared_components=shared, base_strategy=base_kind)

    with patch.object(HyDEBaseline, "_generate_hypothetical_doc", side_effect=lambda query: query):
        control = QueryExpansionOnlyWrapper(retriever.base_retriever, config, shared)
        unscored = control.retrieve(CASE, PROBLEMS, top_k_override=2)
        scored = retriever.retrieve(CASE, PROBLEMS, top_k_override=2)

    assert [result.doc.id for result in unscored] == [1, 2]
    assert [result.doc.id for result in scored] == [2, 1]
    assert [result.final_score for result in scored] == sorted(
        (result.h2l_final_score for result in scored), reverse=True
    )
    for result in scored:
        assert isinstance(result, RetrievalResult)
        assert result.final_score == result.h2l_final_score == result.rerank_score
        assert result.h2l_semantic_used == (base_kind != "bm25_only")
    if base_kind == "bm25_only":
        assert retriever._get_embedder() is None
        assert shared["dense_retriever"].embedder.calls == []
    else:
        assert len(shared["dense_retriever"].embedder.calls) == 2


@pytest.mark.parametrize("baseline_class", [BM25OnlyBaseline, NaiveRAGBaseline, HyDEBaseline])
def test_baseline_result_mutation_and_hyde_metadata(baseline_class, shared):
    with patch("openai.OpenAI"):
        baseline = baseline_class(SimpleNamespace(), shared)
    if baseline_class is HyDEBaseline:
        baseline.llm_client = None
    results = baseline.retrieve("query", top_k_override=2)
    assert len(results) == 2
    assert all(isinstance(result, RetrievalResult) for result in results)
    results[1].rerank_score = 10.0
    assert results[1].final_score == 10.0
    if baseline_class is HyDEBaseline:
        assert all(result.hyde_generation_fallback for result in results)


def test_embedder_lookup_prefers_hybrid_and_handles_empty_attribute():
    retriever = object.__new__(H2LUnifiedRetriever)
    primary, secondary = object(), object()
    retriever.base_retriever = SimpleNamespace(
        dense_retriever=SimpleNamespace(embedder=primary),
        dense=SimpleNamespace(embedder=secondary),
    )
    assert retriever._get_embedder() is primary
    retriever.base_retriever.dense_retriever.embedder = None
    assert retriever._get_embedder() is secondary


def test_each_backbone_has_baseline_control_h2l():
    by_pair = {}
    for name, config in STRATEGY_CONFIGS.items():
        by_pair.setdefault(config["pair_id"], {})[config["group"]] = name
    assert sorted(by_pair) == [1, 2, 3, 4]
    for arms in by_pair.values():
        assert set(arms) == {"baseline", "control", "h2l"}
        control, h2l = STRATEGY_CONFIGS[arms["control"]], STRATEGY_CONFIGS[arms["h2l"]]
        assert control["base_strategy"] == h2l["base_strategy"]
        assert control["needs_problems"] and not control.get("use_h2l_unified")


@pytest.mark.parametrize("problems", [None, PROBLEMS])
def test_control_expands_without_scoring(problems):
    seen = []
    base = SimpleNamespace(retrieve=lambda query, top_k_override: seen.append(query) or [])
    config = H2LConfigV3()
    wrapper = QueryExpansionOnlyWrapper(base, None, None, h2l_config=config)
    assert wrapper.retrieve(CASE, problems, 2) == []
    assert seen == [expand_query_with_problems(CASE, problems, config) if problems else CASE]


@pytest.mark.parametrize("base_kind, dense, reranker", [
    (None, True, True),
    ("hybrid", True, True),
    ("bm25_only", False, False),
    ("naive_rag", True, False),
    ("hyde", True, False),
])
def test_ablation_requests_required_shared_models(base_kind, dense, reranker):
    from unittest.mock import Mock
    from eval.ablation_study import AblationRunner

    runner = Mock()
    ablation = AblationRunner()
    options = {} if base_kind is None else {"base_strategy": base_kind}
    with patch.object(ablation, "_ensure_runner", return_value=runner):
        with patch("h2l.core.H2LUnifiedRetriever") as constructor:
            ablation.create_h2l_retriever(**options)
    runner._ensure_shared_components.assert_called_once_with(
        needs_dense=dense, needs_reranker=reranker,
    )
    assert constructor.call_args.kwargs["base_strategy"] == (base_kind or "hybrid")
    assert constructor.call_args.kwargs["shared_components"] is runner._ensure_shared_components.return_value
