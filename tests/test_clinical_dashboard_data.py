import copy
import hashlib
import json
from pathlib import Path

import pytest

from scripts import build_clinical_dashboard_data as builder
from scripts.build_clinical_dashboard_data import (
    PAIR_DEFINITIONS,
    SOURCE_FILES,
    build_dashboard,
    index_retrieval,
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def dashboard():
    return build_dashboard(ROOT, bootstrap_samples=30)


@pytest.fixture(scope="module")
def artifacts():
    return {name: json.loads((ROOT / path).read_text()) for name, path in SOURCE_FILES.items()}


def test_four_backbone_pairs_use_real_retrieval_not_detector_versions(dashboard):
    assert [(pair["id"], pair["label"], pair["before"], pair["after"]) for pair in dashboard["pairs"]] == PAIR_DEFINITIONS
    assert {system["id"] for system in dashboard["systems"]} == {strategy for pair in PAIR_DEFINITIONS for strategy in pair[2:]}
    assert dashboard["meta"]["schema_version"] == 2
    assert dashboard["meta"]["parallel_model_pairs_verified"] is True
    assert dashboard["meta"]["top_k"] == 15
    assert "versions" not in dashboard
    assert "v0" not in json.dumps(dashboard["pairs"])


def test_every_observation_matches_rankings_and_shared_corpus_qrels(dashboard, artifacts):
    qrels = artifacts["qrels"]["qrels"]
    ids = {case_id: f"CASE-{index + 1:03d}" for index, case_id in enumerate(sorted(qrels))}
    expected_totals = {
        "bm25_only": (165, 1350, 827), "h2l-bm25": (258, 1257, 734),
        "naive_rag": (159, 1356, 833), "h2l-naive_rag": (169, 1346, 823),
        "hyde": (26, 1489, 966), "h2l-hyde": (15, 1500, 977),
        "basic": (214, 1263, 778), "h2l-hybrid": (287, 1208, 705),
    }
    for system in dashboard["systems"]:
        actual = {case["id"]: case for case in system["cases"]}
        assert len(actual) == 101
        for row in artifacts["retrieval"]["per_strategy"][system["id"]]:
            relevant = set(qrels[row["case_id"]])
            predicted = {document["chunk_id"] for document in row["doc_details"]}
            observation = actual[ids[row["case_id"]]]
            assert observation["relevant_document_ids"] == sorted(relevant)
            assert observation["tp_docs"] == sorted(relevant & predicted)
            assert observation["fp_docs"] == sorted(predicted - relevant)
            assert observation["fn_docs"] == sorted(relevant - predicted)
            assert [doc["id"] for doc in observation["retrieved_docs"]] == [doc["chunk_id"] for doc in row["doc_details"]]
            assert [doc["grade"] for doc in observation["retrieved_docs"]] == row["relevance_grades"]
        metrics = system["metrics"]
        assert tuple(metrics[key] for key in ("tp", "fp", "fn")) == expected_totals[system["id"]]
        retrieved_count = metrics["tp"] + metrics["fp"]
        assert metrics["precision"] == metrics["tp"] / retrieved_count
        assert metrics["recall"] == metrics["tp"] / 992
        assert metrics["f1"] == 2 * metrics["tp"] / (retrieved_count + 992)


def test_macro_ranking_scores_match_recorded_shared_qrels_experiment(dashboard, artifacts):
    aggregates = artifacts["retrieval"].get("aggregates") or json.loads(
        (ROOT / SOURCE_FILES["retrieval"]).with_name("proper_eval_latest_summary.json").read_text()
    )["aggregates"]
    for system in dashboard["systems"]:
        recorded = aggregates[system["id"]]
        for public, saved in [
            ("map", "MAP"),
            ("mrr", "MRR"),
            ("ndcg5", "nDCG@5"),
            ("ndcg10", "nDCG@10"),
            ("ndcg15", "nDCG@15"),
        ]:
            assert system["metrics"][public] == pytest.approx(recorded[saved]["mean"], abs=1e-12)
            assert all(0 <= case[public] <= 1 for case in system["cases"])
    hyde = next(pair for pair in dashboard["pairs"] if pair["id"] == "hyde")
    assert hyde["changes"]["fp_reduction"] == -11
    assert hyde["changes"]["precision_relative_pct"] < 0


def test_category_slices_select_whole_queries_and_do_not_assign_diagnoses_to_documents(dashboard):
    systems = {system["id"]: system for system in dashboard["systems"]}
    categories = {category["code"]: category for category in systems["basic"]["categories"]}
    assert {key: categories[key]["support_cases"] for key in ["10", "01", "08", "02", "16"]} == {"10": 29, "01": 10, "08": 9, "02": 9, "16": 3}
    assert categories["10"]["support_labels"] == 32
    for system in systems.values():
        for category in system["categories"]:
            selected = [case for case in system["cases"] if category["code"] in case["gold_categories"]]
            assert len(selected) == category["support_cases"]
            for key in ("tp", "fp", "fn"):
                assert category[key] == sum(case[key] for case in selected)
        # Multiple SOCIAL categories can describe the same query. Summing these
        # slices would double-count documents, unlike exact intersection groups.
        assert sum(category["support_cases"] for category in system["categories"]) > 81
    for pair in dashboard["pairs"]:
        assert sum(group["case_count"] for group in pair["intersections"]) == 101
        for side in ("before", "after"):
            for key in ("tp", "fp", "fn"):
                assert sum(group[f"{side}_{key}"] for group in pair["intersections"]) == systems[pair[side]]["metrics"][key]


def test_sankey_conserves_union_including_new_h2l_documents(dashboard):
    systems = {system["id"]: system for system in dashboard["systems"]}
    for pair in dashboard["pairs"]:
        before, after = systems[pair["before"]], systems[pair["after"]]
        after_by_id = {case["id"]: case for case in after["cases"]}
        total = sum(len({doc["id"] for doc in case["retrieved_docs"]} | {doc["id"] for doc in after_by_id[case["id"]]["retrieved_docs"]}) for case in before["cases"])
        sankey = pair["sankey"]
        nodes = {node["id"]: node for node in sankey["nodes"]}
        for stage in (0, 1):
            assert sum(link["value"] for link in sankey["links"] if nodes[link["source"]]["stage"] == stage) == total
        for node in sankey["nodes"]:
            if node["stage"] == 1:
                assert sum(link["value"] for link in sankey["links"] if link["target"] == node["id"]) == sum(link["value"] for link in sankey["links"] if link["source"] == node["id"])
        assert "h2l_only" in nodes
        for side, system in (("baseline", before), ("h2l", after)):
            for outcome, key in (("relevant", "tp"), ("nonrelevant", "fp")):
                node_id = f"{side}:{outcome}"
                assert sum(link["value"] for link in sankey["links"] if link["source" if side == "baseline" else "target"] == node_id) == system["metrics"][key]


def test_provenance_matches_bytes_and_excludes_case_narratives(dashboard):
    for source in dashboard["meta"]["sources"]:
        assert source["sha256"] == hashlib.sha256((ROOT / source["path"]).read_bytes()).hexdigest()
    serialized = json.dumps(dashboard, ensure_ascii=False)
    for forbidden in ['"case_description"', '"evidence_spans"', '"reasoning"', '"text_preview"', 'CHILD_004', 'MENTAL_008']:
        assert forbidden not in serialized
    assert dashboard["meta"]["clinical_target"] is None
    assert dashboard["meta"]["clinical_validation"] is False
    assert dashboard["meta"]["judgment_method"] == "automated_keyword_matching"
    assert dashboard["meta"]["queries_without_positive_qrels"] == 18
    assert dashboard["meta"]["relevant_case_document_count"] == 992


def test_bootstrap_repeatable_and_missing_denominators_are_null(dashboard):
    assert build_dashboard(ROOT, bootstrap_samples=30) == dashboard
    for system in dashboard["systems"]:
        assert sum(case["recall"] is None for case in system["cases"]) == 18
        for category in system["categories"]:
            if category["support_cases"] == 0:
                assert category["precision"] is None
                assert category["precision_ci95"] is None
                assert category["ndcg5"] is None
            for metric in ("precision", "recall", "f1", "map", "mrr", "ndcg5", "ndcg10", "ndcg15"):
                interval = category[f"{metric}_ci95"]
                if interval is not None:
                    assert 0 <= interval[0] <= interval[1] <= 1 + 1e-12


@pytest.mark.parametrize("fault", ["duplicate_case", "missing_case", "unexpected_case", "malformed_doc", "duplicate_doc", "short_ranking"])
def test_invalid_retrieval_cohort_is_rejected(fault):
    row = {"case_id": "A", "doc_details": [{"chunk_id": f"doc-{index}"} for index in range(15)]}
    rows = [copy.deepcopy(row)]
    if fault == "duplicate_case":
        rows.append(row)
    elif fault == "missing_case":
        rows = []
    elif fault == "unexpected_case":
        rows[0]["case_id"] = "B"
    elif fault == "malformed_doc":
        rows[0]["doc_details"][0] = {}
    elif fault == "duplicate_doc":
        rows[0]["doc_details"][0] = rows[0]["doc_details"][1]
    else:
        rows[0]["doc_details"].pop()
    with pytest.raises(ValueError):
        index_retrieval(rows, {"A"})


@pytest.mark.parametrize("fault,match", [
    ("gold_hash", "gold hash no longer matches"),
    ("qrels_hash", "qrels hash no longer matches"),
    ("grade", "Document grade disagrees"),
    ("metric", "Recorded ranking metric disagrees"),
])
def test_disagreeing_recorded_evidence_fails_closed(tmp_path, monkeypatch, fault, match):
    source = json.loads((ROOT / SOURCE_FILES["retrieval"]).read_text())
    if fault == "gold_hash":
        source["metadata"]["ground_truth_sha256"] = "0" * 64
    elif fault == "qrels_hash":
        source["metadata"]["qrels_sha256"] = "0" * 64
    elif fault == "grade":
        document = source["per_strategy"]["bm25_only"][0]["doc_details"][0]
        document["relevance_grade"] = (document["relevance_grade"] + 1) % 3
    else:
        source["per_strategy"]["bm25_only"][0]["metrics"]["MAP"] = 0.123456
    replacement = tmp_path / "retrieval.json"
    replacement.write_text(json.dumps(source))
    monkeypatch.setitem(SOURCE_FILES, "retrieval", str(replacement))
    with pytest.raises(ValueError, match=match):
        build_dashboard(ROOT, bootstrap_samples=2)


def test_source_changed_during_build_fails_closed(tmp_path, monkeypatch):
    replacement = tmp_path / "taxonomy.json"
    replacement.write_bytes((ROOT / SOURCE_FILES["taxonomy"]).read_bytes())
    monkeypatch.setitem(SOURCE_FILES, "taxonomy", str(replacement))
    original_sankey = builder._sankey

    def replace_after_read(*args, **kwargs):
        result = original_sankey(*args, **kwargs)
        replacement.write_bytes(replacement.read_bytes() + b"\n")
        return result

    monkeypatch.setattr(builder, "_sankey", replace_after_read)
    with pytest.raises(ValueError, match="Source changed while building"):
        build_dashboard(ROOT, bootstrap_samples=2)
