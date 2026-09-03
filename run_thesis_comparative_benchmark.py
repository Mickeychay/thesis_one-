#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Thesis Comparative Benchmark:
1. L1 Baseline (Fast Heuristic)
2. L1 + L2 (h2l/typhoon2-8b-instruct:latest)
3. L1 + L2 (h2l/typhoon2.1-gemma3-4b:latest)
"""

import json
import time
import argparse
from pathlib import Path
from typing import List, Dict, Any, Set, Iterable
from h2l.detector import H2LDetectorV3, codes_refer_to_same_problem

def normalize_code_set(codes: Iterable[str]) -> Set[str]:
    return {str(c).strip().upper() for c in codes if str(c).strip()}

def evaluate_predictions(gold_codes: Set[str], pred_codes: Set[str]):
    tp = 0
    matched_gold = set()
    matched_pred = set()

    for p in pred_codes:
        for g in gold_codes:
            if p == g or codes_refer_to_same_problem(p, g):
                tp += 1
                matched_gold.add(g)
                matched_pred.add(p)
                break

    fp = len(pred_codes) - len(matched_pred)
    fn = len(gold_codes) - len(matched_gold)

    precision = tp / len(pred_codes) if pred_codes else (1.0 if not gold_codes else 0.0)
    recall = tp / len(gold_codes) if gold_codes else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "exact_match": int(matched_gold == gold_codes and fp == 0)
    }

def run_benchmark(max_cases: int = None):
    print("=" * 80)
    print("🚀 RUNNING THESIS COMPARATIVE BENCHMARK")
    print("   Models: [L1 Baseline] vs [h2l/typhoon2-8b] vs [h2l/typhoon2.1-gemma3-4b]")
    print("=" * 80)

    gt_path = Path("data/expanded_ground_truth.json")
    with open(gt_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    cases = data if isinstance(data, list) else data.get("cases", [])
    if max_cases:
        cases = cases[:max_cases]
    print(f"📊 Total Test Cases to evaluate: {len(cases)}\n")

    configs = [
        {"name": "L1 Baseline (Fast Mode)", "enable_l2": False, "model": None},
        {"name": "L1 + L2 (h2l/typhoon2-8b-instruct:latest)", "enable_l2": True, "model": "h2l/typhoon2-8b-instruct:latest"},
        {"name": "L1 + L2 (h2l/typhoon2.1-gemma3-4b:latest)", "enable_l2": True, "model": "h2l/typhoon2.1-gemma3-4b:latest"},
    ]

    benchmark_summary = {}

    for cfg in configs:
        cfg_name = cfg["name"]
        print(f"\n▶ Evaluating: {cfg_name} ...")
        detector = H2LDetectorV3(
            enable_l2=cfg["enable_l2"]
        )

        total_cases = len(cases)
        total_tp, total_fp, total_fn = 0, 0, 0
        precisions, recalls, f1s, exact_matches = [], [], [], []
        l2_triggered_count = 0
        t0_all = time.perf_counter()

        for idx, case in enumerate(cases, 1):
            text = case.get("case_description") or case.get("text") or ""
            gold_codes = normalize_code_set(case.get("expected_diagnosis") or case.get("problem_codes") or [])

            res = detector.detect_with_metadata(
                text,
                use_l2=cfg["enable_l2"],
                l2_model=cfg["model"],
                baseline_mode=(not cfg["enable_l2"])
            )

            pred_codes = normalize_code_set([p["code"] for p in res["problems"]])
            metrics = evaluate_predictions(gold_codes, pred_codes)

            total_tp += metrics["tp"]
            total_fp += metrics["fp"]
            total_fn += metrics["fn"]
            precisions.append(metrics["precision"])
            recalls.append(metrics["recall"])
            f1s.append(metrics["f1"])
            exact_matches.append(metrics["exact_match"])

            if res.get("metadata", {}).get("l2_count", 0) > 0 or len(res.get("metadata", {}).get("needs_l2_validation", [])) > 0:
                l2_triggered_count += 1

            if idx % 5 == 0 or idx == total_cases:
                print(f"   Processed [{idx}/{total_cases}] cases | Avg F1: {(sum(f1s)/len(f1s)):.3f}")

        t1_all = time.perf_counter()
        total_time = t1_all - t0_all
        avg_latency_ms = (total_time / total_cases) * 1000

        micro_p = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
        micro_r = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
        micro_f1 = (2 * micro_p * micro_r / (micro_p + micro_r)) if (micro_p + micro_r) > 0 else 0.0

        macro_p = sum(precisions) / total_cases
        macro_r = sum(recalls) / total_cases
        macro_f1 = sum(f1s) / total_cases
        accuracy = sum(exact_matches) / total_cases

        benchmark_summary[cfg_name] = {
            "micro_precision": round(micro_p, 4),
            "micro_recall": round(micro_r, 4),
            "micro_f1": round(micro_f1, 4),
            "macro_precision": round(macro_p, 4),
            "macro_recall": round(macro_r, 4),
            "macro_f1": round(macro_f1, 4),
            "exact_match_accuracy": round(accuracy, 4),
            "total_tp": total_tp,
            "total_fp": total_fp,
            "total_fn": total_fn,
            "total_time_seconds": round(total_time, 2),
            "avg_latency_ms": round(avg_latency_ms, 2),
            "l2_trigger_rate": round(l2_triggered_count / total_cases, 4)
        }

    # Save artifact
    out_dir = Path("evaluation_results")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "thesis_comparative_benchmark.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(benchmark_summary, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 80)
    print("📊 BENCHMARK COMPARATIVE RESULTS SUMMARY")
    print("=" * 80)
    print(f"{'Configuration':<45} | {'Prec':<7} | {'Rec':<7} | {'F1':<7} | {'Latency':<10}")
    print("-" * 80)
    for name, stats in benchmark_summary.items():
        print(f"{name:<45} | {stats['macro_precision']:<7.3f} | {stats['macro_recall']:<7.3f} | {stats['macro_f1']:<7.3f} | {stats['avg_latency_ms']:<8.1f} ms")
    print("=" * 80)
    print(f"Results saved to: {out_file}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-cases", type=int, default=None, help="Number of cases to run")
    args = parser.parse_args()
    run_benchmark(args.max_cases)
