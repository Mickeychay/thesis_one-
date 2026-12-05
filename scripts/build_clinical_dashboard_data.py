#!/usr/bin/env python3
"""Build four recorded Baseline/H2L retrieval pairs against one shared corpus qrels.

This exports document retrieval evidence, never detector-version comparisons or
invented patient results. Original experiment artifacts are read without mutation.
"""

import argparse
import hashlib
import json
import math
import random
import re
from collections import Counter
from pathlib import Path


SOURCE_FILES = {
    "gold": "data/expanded_ground_truth.json",
    "taxonomy": "data/problem_codes.json",
    "retrieval": "evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json",
    "qrels": "evaluation_results/automated_corpus_qrels_current.json",
}
PAIR_DEFINITIONS = [
    ("bm25", "BM25", "bm25_only", "h2l-bm25"),
    ("dense", "Dense / Naive RAG", "naive_rag", "h2l-naive_rag"),
    ("hyde", "HyDE", "hyde", "h2l-hyde"),
    ("hybrid", "Hybrid", "basic", "h2l-hybrid"),
]
BOOTSTRAP_SEED = 20261018
TOP_K = 15
RATE_METRICS = ("precision", "recall", "f1")
MACRO_METRICS = ("map", "mrr", "ndcg5", "ndcg10", "ndcg15")


def social_code(code):
    return isinstance(code, str) and re.fullmatch(r"(?:0[1-9]|1[0-9])\d{2}", code) is not None


def index_retrieval(rows, expected_ids):
    """Reject incomplete cohorts and ambiguous document rankings instead of filling gaps."""
    if not isinstance(rows, list):
        raise ValueError("Selected strategy has no case-level retrieval results")
    indexed = {}
    for row in rows:
        case_id = row.get("case_id")
        if case_id in indexed:
            raise ValueError(f"Duplicate retrieval case: {case_id}")
        documents = row.get("doc_details")
        recorded_metrics = row.get("metrics") if isinstance(row.get("metrics"), dict) else {}
        recorded_total_docs = recorded_metrics.get("total_docs")
        expected_count = (
            recorded_total_docs
            if isinstance(recorded_total_docs, int) and 0 < recorded_total_docs <= TOP_K
            else TOP_K
        )
        if not isinstance(documents, list) or len(documents) != expected_count:
            raise ValueError(f"Expected {expected_count} ranked documents: {case_id}")
        document_ids = [document.get("chunk_id") for document in documents]
        if any(not isinstance(doc_id, str) or not doc_id for doc_id in document_ids):
            raise ValueError(f"Malformed document identifier: {case_id}")
        if len(set(document_ids)) != len(document_ids):
            raise ValueError(f"Duplicate ranked document: {case_id}")
        indexed[case_id] = row
    if set(indexed) != set(expected_ids):
        raise ValueError("Retrieval cohort does not exactly match the test split")
    return indexed


def _ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def _metrics(tp, fp, fn):
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": _ratio(tp, tp + fp),
        "recall": _ratio(tp, tp + fn),
        "f1": _ratio(2 * tp, 2 * tp + fp + fn),
        "fp_per_tp": _ratio(fp, tp),
    }


def _quantile(values, probability):
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def _summary(cases, resamples, category=None):
    # A category selects complete test queries with that gold category. These
    # slices may overlap; a retrieved document is not assigned a diagnosis code.
    selected = [(index, case) for index, case in enumerate(cases) if category is None or category in case["gold_categories"]]
    totals = [sum(case[key] for _, case in selected) for key in ("tp", "fp", "fn")]
    result = _metrics(*totals)
    for metric in MACRO_METRICS:
        result[metric] = sum(case[metric] for _, case in selected) / len(selected) if selected else None
    samples = {metric: [] for metric in RATE_METRICS + MACRO_METRICS}
    for weights in resamples:
        weighted = [(case, weights.get(index, 0)) for index, case in selected if weights.get(index, 0)]
        n = sum(weight for _, weight in weighted)
        if not n:
            continue
        counts = [sum(case[key] * weight for case, weight in weighted) for key in ("tp", "fp", "fn")]
        for metric, value in _metrics(*counts).items():
            if metric in RATE_METRICS and value is not None:
                samples[metric].append(value)
        for metric in MACRO_METRICS:
            samples[metric].append(sum(case[metric] * weight for case, weight in weighted) / n)
    for metric, values in samples.items():
        result[f"{metric}_ci95"] = [_quantile(values, 0.025), _quantile(values, 0.975)] if values else None
        result[f"{metric}_ci_valid_replicates"] = len(values)
    return result


def _ranking_metrics(grades, relevant_grades):
    relevant_total = len(relevant_grades)
    hits, ap, reciprocal = 0, 0.0, 0.0
    for rank, grade in enumerate(grades, 1):
        if grade >= 1:
            hits += 1
            ap += hits / rank
            if reciprocal == 0:
                reciprocal = 1 / rank
    # Recorded experiment convention: queries with no positive qrels contribute
    # zero to macro AP and nDCG. Micro recall remains undefined for that query.
    result = {"map": ap / relevant_total if relevant_total else 0.0, "mrr": reciprocal}
    ideal = sorted(relevant_grades, reverse=True)
    for cutoff in (5, 10, 15):
        dcg = sum((2 ** grade - 1) / math.log2(rank + 1) for rank, grade in enumerate(grades[:cutoff], 1))
        idcg = sum((2 ** grade - 1) / math.log2(rank + 1) for rank, grade in enumerate(ideal[:cutoff], 1))
        result[f"ndcg{cutoff}"] = dcg / idcg if idcg else 0.0
    return result


def _relative_change(before, after):
    return (after - before) / before * 100 if before not in (None, 0) and after is not None else None


def _intersections(before, after):
    groups = {}
    after_by_id = {case["id"]: case for case in after["cases"]}
    for case in before["cases"]:
        categories = tuple(case["gold_categories"])
        key = "-".join(categories) or "none"
        group = groups.setdefault(key, {
            "id": key, "categories": list(categories), "case_count": 0,
            "before_tp": 0, "after_tp": 0, "before_fp": 0, "after_fp": 0,
            "before_fn": 0, "after_fn": 0,
        })
        group["case_count"] += 1
        for metric in ("tp", "fp", "fn"):
            group[f"before_{metric}"] += case[metric]
            group[f"after_{metric}"] += after_by_id[case["id"]][metric]
    for group in groups.values():
        group["fp_reduction"] = group["before_fp"] - group["after_fp"]
        group["kind"] = "none" if not group["categories"] else "single" if len(group["categories"]) == 1 else "dual" if len(group["categories"]) == 2 else "multiple"
    return sorted(groups.values(), key=lambda group: (-group["case_count"], group["id"]))


def _sankey(before, after):
    """Conserve the union of retrieved case-document pairs, including new H2L results."""
    nodes, links = {}, Counter()
    after_by_id = {case["id"]: case for case in after["cases"]}
    for case in before["cases"]:
        comparison = after_by_id[case["id"]]
        baseline_ids = {document["id"] for document in case["retrieved_docs"]}
        h2l_ids = {document["id"] for document in comparison["retrieved_docs"]}
        relevant = set(case["relevant_document_ids"])
        for document in baseline_ids | h2l_ids:
            correct = document in relevant
            first = "relevant" if correct else "nonrelevant"
            source = f"baseline:{first}" if document in baseline_ids else "baseline:absent"
            middle = "retained" if document in baseline_ids & h2l_ids else "baseline_only" if document in baseline_ids else "h2l_only"
            target = f"h2l:{first}" if document in h2l_ids else "h2l:absent"
            stage_labels = {
                "baseline:relevant": "Baseline · เกี่ยวข้อง", "baseline:nonrelevant": "Baseline · ไม่เกี่ยวข้อง", "baseline:absent": "นอกผล Baseline",
                "retained": "พบทั้งสองระบบ", "baseline_only": "พบเฉพาะ Baseline", "h2l_only": "พบเฉพาะ H2L",
                "h2l:relevant": "H2L · เกี่ยวข้อง", "h2l:nonrelevant": "H2L · ไม่เกี่ยวข้อง", "h2l:absent": "นอกผล H2L",
            }
            for stage, node in enumerate((source, middle, target)):
                nodes[node] = {"id": node, "label": stage_labels[node], "stage": stage}
            links[(source, middle)] += 1
            links[(middle, target)] += 1
    return {
        "nodes": sorted(nodes.values(), key=lambda node: (node["stage"], node["id"])),
        "links": [{"source": source, "target": target, "value": value} for (source, target), value in sorted(links.items())],
        "unit": "คู่รายการทดสอบ–เอกสาร จากผลรวมของทั้งสองระบบ (case–document)",
        "method": "ติดตามเอกสารที่พบร่วมกันหรือพบเพียงระบบเดียว โดย relevance grade มาจาก qrels เดียวกัน ไม่ใช่เหตุและผลทางคลินิก",
    }


def build_dashboard(root, bootstrap_samples=2000):
    root = Path(root)
    if bootstrap_samples < 1:
        raise ValueError("bootstrap_samples must be positive")
    source_bytes = {key: (root / path).read_bytes() for key, path in SOURCE_FILES.items()}
    sources = {key: json.loads(content) for key, content in source_bytes.items()}
    hashes = {key: hashlib.sha256(content).hexdigest() for key, content in source_bytes.items()}
    test_cases = [case for case in sources["gold"]["cases"] if case.get("split") == "test"]
    gold = {case["case_id"]: case for case in test_cases}
    if len(gold) != len(test_cases) or len(gold) != 101:
        raise ValueError("Expected exactly 101 unique recorded test queries")
    ids = sorted(gold)
    public_ids = {case_id: f"CASE-{index + 1:03d}" for index, case_id in enumerate(ids)}
    metadata = sources["retrieval"].get("metadata", {})
    qrels_meta = sources["qrels"].get("metadata", {})
    qrels = sources["qrels"].get("qrels", {})
    if metadata.get("top_k") != TOP_K or metadata.get("problem_source") != "detected" or metadata.get("status") != "complete":
        raise ValueError("Expected complete detected-problem top-15 retrieval artifact")
    for name, source_meta in (("retrieval", metadata), ("qrels", qrels_meta)):
        if source_meta.get("ground_truth_sha256") != hashes["gold"]:
            raise ValueError(f"Recorded gold hash no longer matches for {name}")
    if metadata.get("qrels_sha256") != hashes["qrels"]:
        raise ValueError("Recorded shared qrels hash no longer matches")
    if set(qrels) != set(ids):
        raise ValueError("Shared qrels cohort does not match the test split")
    if qrels_meta.get("judgment_method") != "automated_keyword_matching" or (
        metadata.get("judgment_method") not in (None, "automated_keyword_matching")
    ):
        raise ValueError("Unexpected qrels judgment method")
    if any(not isinstance(grades, dict) or any(grade not in (1, 2) for grade in grades.values()) for grades in qrels.values()):
        raise ValueError("Malformed positive corpus relevance grades")
    categories = [f"{index:02d}" for index in range(1, 20)]
    labels = {}
    for category in categories:
        names = [problem.get("category", "") for code, problem in sorted(sources["taxonomy"].items()) if social_code(code) and code.startswith(category)]
        labels[category] = re.sub(r"^\d{2}\s*[:\-]\s*", "", next((name for name in names if name), f"หมวด {category}XX"))
    rng = random.Random(BOOTSTRAP_SEED)
    resamples = [Counter(rng.choices(range(len(ids)), k=len(ids))) for _ in range(bootstrap_samples)]
    systems = []
    for pair_id, pair_label, baseline, h2l in PAIR_DEFINITIONS:
        for kind, strategy in (("baseline", baseline), ("h2l", h2l)):
            rows = index_retrieval(sources["retrieval"].get("per_strategy", {}).get(strategy), ids)
            observations = []
            for case_id in ids:
                row = rows[case_id]
                relevant = set(qrels[case_id])
                documents = []
                for rank, document in enumerate(row["doc_details"], 1):
                    doc_id = document["chunk_id"]
                    grade = qrels[case_id].get(doc_id, 0)
                    if document.get("relevance_grade") != grade:
                        raise ValueError(f"Document grade disagrees with shared qrels: {strategy}/{case_id}")
                    documents.append({"id": doc_id, "rank": rank, "grade": grade})
                grades = [document["grade"] for document in documents]
                if row.get("relevance_grades") != grades or row.get("metrics", {}).get("total_relevant") != len(relevant):
                    raise ValueError(f"Recorded relevance counts disagree with shared qrels: {strategy}/{case_id}")
                ranking = _ranking_metrics(grades, list(qrels[case_id].values()))
                for public, saved in (("map", "MAP"), ("mrr", "MRR"), ("ndcg5", "nDCG@5"), ("ndcg10", "nDCG@10"), ("ndcg15", "nDCG@15")):
                    recorded = row.get("metrics", {}).get(saved)
                    if not isinstance(recorded, (int, float)) or not math.isclose(ranking[public], recorded, rel_tol=1e-9, abs_tol=1e-12):
                        raise ValueError(f"Recorded ranking metric disagrees with shared qrels: {strategy}/{case_id}/{saved}")
                retrieved = {document["id"] for document in documents}
                tp, fp, fn = retrieved & relevant, retrieved - relevant, relevant - retrieved
                expected_codes = {problem["code"] for problem in gold[case_id].get("expected_diagnosis", {}).get("problem_list", []) if problem.get("code_type") == "SOCIAL"}
                if any(not social_code(code) for code in expected_codes):
                    raise ValueError("SOCIAL gold contains a code outside 01XX–19XX")
                observations.append({
                    "id": public_ids[case_id], "gold_codes": sorted(expected_codes),
                    "gold_categories": sorted({code[:2] for code in expected_codes}),
                    "relevant_document_ids": sorted(relevant), "retrieved_docs": documents,
                    "tp_docs": sorted(tp), "fp_docs": sorted(fp), "fn_docs": sorted(fn),
                    **_metrics(len(tp), len(fp), len(fn)), **ranking,
                })
            category_metrics = []
            for category in categories:
                category_metrics.append({
                    "code": category, "label": labels[category],
                    "support_cases": sum(category in case["gold_categories"] for case in observations),
                    "support_labels": sum(sum(code.startswith(category) for code in case["gold_codes"]) for case in observations),
                    **_summary(observations, resamples, category),
                })
            systems.append({
                "id": strategy, "label": f"{'Baseline' if kind == 'baseline' else 'H2L'} · {pair_label}",
                "kind": kind, "pair_id": pair_id,
                "description": f"{'Baseline' if kind == 'baseline' else 'H2L'} บน {pair_label}; เอกสาร {TOP_K} อันดับแรก",
                "source": SOURCE_FILES["retrieval"], "metrics": _summary(observations, resamples),
                "categories": category_metrics, "cases": observations,
            })
    by_id = {system["id"]: system for system in systems}
    pairs = []
    for pair_id, label, before_id, after_id in PAIR_DEFINITIONS:
        before, after = by_id[before_id], by_id[after_id]
        old, new = before["metrics"], after["metrics"]
        pairs.append({
            "id": pair_id, "label": label, "before": before_id, "after": after_id,
            "changes": {
                "precision_relative_pct": _relative_change(old["precision"], new["precision"]),
                "precision_points": (new["precision"] - old["precision"]) * 100,
                "recall_points": (new["recall"] - old["recall"]) * 100,
                "f1_relative_pct": _relative_change(old["f1"], new["f1"]),
                "fp_reduction": old["fp"] - new["fp"],
                "fp_reduction_pct": -_relative_change(old["fp"], new["fp"]),
                "fp_per_tp_reduction_pct": -_relative_change(old["fp_per_tp"], new["fp_per_tp"]),
            },
            "intersections": _intersections(before, after), "sankey": _sankey(before, after),
        })
    payload = {
        "meta": {
            "schema_version": 2, "title": "Baseline vs H2L", "case_count": len(ids), "top_k": TOP_K,
            "gold_label_count": sum(len(case["gold_codes"]) for case in systems[0]["cases"]),
            "relevant_case_document_count": sum(len(qrels[case_id]) for case_id in ids),
            "queries_without_positive_qrels": sum(not qrels[case_id] for case_id in ids),
            "scope": "ผลค้นคืนเอกสาร 15 อันดับแรก เทียบ Baseline กับ H2L บน 101 รายการทดสอบและ corpus qrels ชุดเดียวกัน",
            "scoring": "TP=เอกสารเกี่ยวข้องที่ค้นพบ (grade≥1), FP=เอกสารไม่เกี่ยวข้องที่ค้นพบ (grade=0), FN=เอกสารเกี่ยวข้องใน corpus qrels ที่ไม่อยู่ใน 15 อันดับแรก; Precision/Recall/F1 รวมจำนวนแบบ micro; MAP/MRR/nDCG เฉลี่ยรายรายการทดสอบแบบ macro",
            "category_scoring": "เลือกทั้งรายการทดสอบที่มีหมวด SOCIAL 01XX–19XX นั้นใน gold; รายการหนึ่งอยู่ได้หลายหมวด จึงไม่ควรรวมผลทุกหมวดเข้าด้วยกัน และไม่ใช่ความแม่นยำในการวินิจฉัยรหัส",
            "case_definition": "101 รายการทดสอบจากข้อมูลวิจัย (test split รุ่นปัจจุบัน รวมข้อความดัดแปลงและการทดสอบเชิงปฏิปักษ์ ไม่ใช่ผู้ป่วยอิสระ 101 คน)",
            "historical": False, "current_runtime_benchmark": True, "clinical_validation": False, "clinical_target": None,
            "parallel_model_pairs_verified": True, "comparison_design": "4 คู่ Baseline/H2L ที่ใช้ retrieval backbone ตรงกัน: BM25, Dense, HyDE และ Hybrid",
            "method": "ประเมินใหม่ครบ 101 เคส × 12 กลยุทธ์ (top_k=15, detected problems, live HyDE/L2 Ollama 0 fallback) เทียบ automated_corpus_qrels_current เดียวกัน; บางเคสของกลยุทธ์ที่กรองหมวดคืน 5–6 เอกสารตามจริง",
            "default_pair": "hybrid", "judgment_method": "automated_keyword_matching",
            "judgment_label": "automated_corpus_qrels_not_human_judgment",
            "qrels_method": "เกรดความเกี่ยวข้อง 0/1/2 สร้างด้วยการจับคู่คำอัตโนมัติ ไม่ใช่การตัดสินโดยผู้เชี่ยวชาญ",
            "zero_qrels_convention": "18 รายการไม่มีเอกสารที่ได้เกรดบวก: Recall รายรายการเป็น null; macro MAP/nDCG ใช้ 0 ตาม protocol ที่บันทึกไว้",
            "taxonomy_matches_recorded": metadata.get("taxonomy_sha256") == hashes["taxonomy"],
            "recorded_taxonomy_sha256": metadata.get("taxonomy_sha256"),
            "ci": {
                "method": "paired test-query bootstrap percentile", "confidence": 0.95,
                "samples": bootstrap_samples, "seed": BOOTSTRAP_SEED, "sampling_unit": "test-query row",
                "note": "สุ่มรายการทดสอบพร้อมกันทั้ง 8 ระบบ ใช้ percentile 2.5–97.5%; ตัด replicate ที่ตัวหารเป็นศูนย์; ช่วงเชิงสำรวจยังไม่จัดกลุ่ม paraphrase จึงไม่ใช่ช่วงรับรองการใช้งานทางคลินิก",
            },
            "sources": [{"id": key, "path": SOURCE_FILES[key], "sha256": hashes[key]} for key in SOURCE_FILES],
            "privacy": "CASE-001…CASE-101 เรียงตามรหัสต้นฉบับ ส่งออกเฉพาะรหัสปัญหา รหัส chunk และผลเชิงตัวเลข ไม่มีข้อความเคสหรือหลักฐานที่ระบุตัวบุคคล",
            "limitations": [
                "ผลนี้ประเมินการค้นคืนเอกสาร ไม่ใช่ความไวหรือความจำเพาะในการวินิจฉัยปัญหาของผู้ป่วย",
                "qrels สร้างด้วยการจับคู่คำอัตโนมัติ ค่าที่ได้จึงขึ้นกับข้อจำกัดของเกณฑ์อัตโนมัติ ยังไม่ใช่ความเห็นผู้เชี่ยวชาญ",
                "ผลชุดนี้ประเมินด้วย taxonomy และ ground truth รุ่นปัจจุบันแล้ว แต่ยังมี 2 เคสทดสอบใน split ที่คงรหัส F91 ให้ NSSI ซึ่งรอผู้เชี่ยวชาญ adjudicate และ RQ1–RQ6 ยังรอการรันซ้ำ",
                "FP คือเอกสารที่ qrels ให้เกรด 0 ไม่ใช่จำนวนสัญญาณเตือนทางคลินิกหรือการวัด alert fatigue",
                "Baseline ไม่มีขั้นตรวจจับปัญหาแบบ H2L จึงไม่แสดงคะแนน detector เป็นศูนย์เพื่อเปรียบเทียบแทนข้อมูลที่ไม่มี",
                "หมวด gold พบร่วมกันได้ แต่ไม่พิสูจน์ลำดับสาเหตุ; กราฟการไหลติดตามเอกสารเท่านั้น",
                "HyDE อาจเพิ่มคะแนนการจัดอันดับบางมาตรวัด แต่จำนวนเอกสารเกี่ยวข้องที่ค้นพบลดลง; แสดงผลตามค่าจริงทั้งสองด้าน",
            ],
        },
        "systems": systems, "pairs": pairs,
    }
    for key, path in SOURCE_FILES.items():
        if hashlib.sha256((root / path).read_bytes()).hexdigest() != hashes[key]:
            raise ValueError(f"Source changed while building dashboard: {path}")
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, default=Path("frontend/public/clinical-dashboard-data.json"))
    parser.add_argument("--bootstrap-samples", type=int, default=2000)
    args = parser.parse_args()
    result = build_dashboard(args.root, args.bootstrap_samples)
    destination = args.output if args.output.is_absolute() else args.root / args.output
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {destination}: {result['meta']['case_count']} test queries, {len(result['pairs'])} Baseline/H2L pairs, top {TOP_K}")


if __name__ == "__main__":
    main()
