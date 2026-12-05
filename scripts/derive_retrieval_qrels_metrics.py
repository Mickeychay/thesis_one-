#!/usr/bin/env python3
"""Recompute retrieval metrics from completed rankings and shared corpus qrels."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.evaluate_h2l_proper import compute_all_metrics

STRATEGY_SOURCES = {
    "bm25_only": "score_fix_bm25_final_20260911/proper_eval_cases_20260911_005933.json",
    "expand-bm25": "score_fix_bm25_final_20260911/proper_eval_cases_20260911_005933.json",
    "h2l-bm25": "score_fix_bm25_final_20260911/proper_eval_cases_20260911_005933.json",
    "naive_rag": "score_fix_dense_final_20260911_v3/proper_eval_cases_20260911_010638.json",
    "expand-naive_rag": "score_fix_dense_final_20260911_v3/proper_eval_cases_20260911_010638.json",
    "h2l-naive_rag": "score_fix_dense_final_20260911_v3/proper_eval_cases_20260911_010638.json",
    "hyde": "score_fix_hyde_final_20260911/proper_eval_cases_20260911_014500.json",
    "expand-hyde": "score_fix_hyde_final_20260911/proper_eval_cases_20260911_014500.json",
    "h2l-hyde": "score_fix_hyde_final_20260911/proper_eval_cases_20260911_014500.json",
    "basic": "score_fix_hybrid_manual_20260911/proper_eval_cases_20260912_025504.json",
    "expand-hybrid": "score_fix_hybrid_manual_20260911/proper_eval_cases_20260912_025504.json",
    "h2l-hybrid": "score_fix_hybrid_manual_20260911/proper_eval_cases_20260912_025504.json",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qrels", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--expected-cases", type=int, default=101)
    args = parser.parse_args()

    qrels_payload = json.loads(args.qrels.read_text(encoding="utf-8"))
    qrels = qrels_payload["qrels"]
    source_payloads = {}
    for relative_path in sorted(set(STRATEGY_SOURCES.values())):
        path = ROOT / "evaluation_results" / relative_path
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("metadata", {}).get("status") != "complete":
            raise SystemExit(f"Source artifact is not complete: {path}")
        source_payloads[relative_path] = payload

    per_strategy = {}
    aggregates = {}
    for strategy, relative_path in STRATEGY_SOURCES.items():
        rows = source_payloads[relative_path]["per_strategy"][strategy]
        if len(rows) != args.expected_cases:
            raise SystemExit(f"{strategy}: expected {args.expected_cases} rows, got {len(rows)}")
        seen = set()
        derived_rows = []
        values = {}
        for row in rows:
            case_id = row["case_id"]
            if case_id in seen:
                raise SystemExit(f"{strategy}: duplicate case_id {case_id}")
            seen.add(case_id)
            case_qrels = qrels.get(case_id, {})
            grades = []
            details = []
            for detail in row["doc_details"]:
                grade = int(case_qrels.get(detail["chunk_id"], 0))
                grades.append(grade)
                updated_detail = dict(detail)
                updated_detail["relevance_grade"] = grade
                details.append(updated_detail)
            all_grades = list(case_qrels.values())
            metrics = compute_all_metrics(
                grades,
                [3, 5, 10, 15],
                corpus_total_relevant=sum(grade >= 1 for grade in all_grades),
                corpus_qrel_grades=all_grades,
            )
            for key in ("retrieval_time", "num_detected_problems", "detected_codes", "problem_source"):
                if key in row["metrics"]:
                    metrics[key] = row["metrics"][key]
            derived = dict(row)
            derived["metrics"] = metrics
            derived["doc_details"] = details
            derived["relevance_grades"] = grades
            derived["relevance_judgment"] = "automated_keyword_matching_corpus_qrels"
            derived_rows.append(derived)
            for key, value in metrics.items():
                if isinstance(value, (int, float)):
                    values.setdefault(key, []).append(value)
        if len(seen) != args.expected_cases:
            raise SystemExit(f"{strategy}: unique case count mismatch")
        per_strategy[strategy] = derived_rows
        aggregates[strategy] = {
            key: {
                "mean": float(np.mean(items)),
                "std": float(np.std(items)),
                "median": float(np.median(items)),
                "min": float(np.min(items)),
                "max": float(np.max(items)),
                "n": len(items),
                "values": items,
                "case_ids": [row["case_id"] for row in derived_rows],
            }
            for key, items in values.items()
        }

    source_paths = {path: ROOT / "evaluation_results" / path for path in set(STRATEGY_SOURCES.values())}
    reference_meta = next(iter(source_payloads.values())).get("metadata", {})
    try:
        qrels_rel = str(args.qrels.resolve().relative_to(ROOT))
    except ValueError:
        qrels_rel = str(args.qrels)
    inherited_fields = (
        "ground_truth_path",
        "ground_truth_sha256",
        "taxonomy_path",
        "taxonomy_sha256",
        "corpus_sha256",
        "evaluation_code_sha256",
        "baselines_code_sha256",
        "h2l_core_sha256",
        "detector_code_sha256",
        "retriever_code_sha256",
        "embedding_model",
        "rerank_model",
        "use_rerank",
        "llm",
        "environment",
        "generation_integrity",
        "detection_snapshot_path",
        "detection_snapshot_sha256",
    )
    metadata = {
        "timestamp": datetime.now().astimezone().isoformat(),
        "status": "complete",
        "num_cases": args.expected_cases,
        "split": "test",
        "top_k": 15,
        "problem_source": "detected",
        "judgment_method": "automated_keyword_matching",
        "judgment_label": "automated_corpus_qrels_not_human_judgment",
        "qrels_path": qrels_rel,
        "qrels_sha256": sha256(args.qrels),
        "qrels_metadata": qrels_payload.get("metadata", {}),
        "source_artifacts": {
            f"evaluation_results/{path}": sha256(full_path)
            for path, full_path in sorted(source_paths.items())
        },
        "strategy_source_mapping": {
            strategy: f"evaluation_results/{path}"
            for strategy, path in STRATEGY_SOURCES.items()
        },
        "note": "Rankings are taken from completed 101-case artifacts; relevance grades and derived metrics are recomputed against one shared corpus qrels file.",
        **{
            key: reference_meta[key]
            for key in inherited_fields
            if key in reference_meta
        },
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    payload = {"metadata": metadata, "per_strategy": per_strategy, "aggregates": aggregates}
    (args.output_dir / "retrieval_qrels_cases.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (args.output_dir / "retrieval_qrels_summary.json").write_text(
        json.dumps({"metadata": metadata, "aggregates": aggregates}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {args.output_dir / 'retrieval_qrels_cases.json'}")
    for strategy, metrics in aggregates.items():
        print(
            f"{strategy}: MAP={metrics['MAP']['mean']:.6f} "
            f"MRR={metrics['MRR']['mean']:.6f} "
            f"nDCG@10={metrics['nDCG@10']['mean']:.6f} "
            f"nDCG@15={metrics['nDCG@15']['mean']:.6f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
