#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Evaluate L1 Variants on 101 Test Split Cases:
1. L1 Raw Lexical Baseline (baseline_mode=True)
2. L1 Context-Gated Engine (baseline_mode=False, use_l2=False)
"""

import json
import time
from pathlib import Path
from eval.evaluate_h2l_proper import load_test_cases_from_ground_truth, load_problem_taxonomy
from h2l.detector import H2LDetectorV3, codes_refer_to_same_problem

test_cases = load_test_cases_from_ground_truth("data/expanded_ground_truth.json")
print(f"📊 Loaded {len(test_cases)} official test cases.")

detector = H2LDetectorV3(enable_l2=False)

def eval_detector(mode_name, baseline_mode):
    tp_total, fp_total, fn_total = 0, 0, 0
    precisions, recalls, f1s = [], [], []
    # Exact match, defined as compare_l2_models.py defines it: the predicted code
    # set equals the gold set (fp == 0 and fn == 0). Table 4.2 used to carry this
    # column as a literal 0.099 / 0.228 hardcoded in
    # summarize_thesis_master_results.py because this script never computed it;
    # both literals turned out to disagree with the measured values.
    exact_matches = 0
    # Per-case precision is undefined when a variant predicts nothing. The
    # reported macro-P awards 1.0 in that case when gold is also empty, which
    # inflates the average by rewarding silence on true negatives. Both the
    # as-reported figure and the average restricted to cases where precision is
    # defined are emitted, so the chapter can disclose the difference instead of
    # the choice being invisible.
    precisions_defined = []
    empty_prediction_empty_gold = 0
    empty_prediction_with_gold = 0
    t0 = time.perf_counter()

    for case in test_cases:
        text = case.get("case_description", "")
        diag = case.get("expected_diagnosis", {})
        plist = diag.get("problem_list", []) if isinstance(diag, dict) else []
        gold_codes = {str(item["code"]).strip().upper() for item in plist if isinstance(item, dict) and "code" in item}

        res = detector.detect_with_metadata(text, use_l2=False, baseline_mode=baseline_mode)
        pred_codes = {str(p["code"]).strip().upper() for p in res["problems"]}

        matched_gold = set()
        matched_pred = set()
        for p in pred_codes:
            for g in gold_codes:
                if p == g or codes_refer_to_same_problem(p, g):
                    matched_gold.add(g)
                    matched_pred.add(p)
                    break

        tp = len(matched_pred)
        fp = len(pred_codes) - len(matched_pred)
        fn = len(gold_codes) - len(matched_gold)

        prec = tp / len(pred_codes) if pred_codes else (1.0 if not gold_codes else 0.0)
        rec = tp / len(gold_codes) if gold_codes else 1.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

        if pred_codes:
            precisions_defined.append(tp / len(pred_codes))
        elif gold_codes:
            empty_prediction_with_gold += 1
        else:
            empty_prediction_empty_gold += 1

        if fp == 0 and fn == 0:
            exact_matches += 1

        tp_total += tp
        fp_total += fp
        fn_total += fn
        precisions.append(prec)
        recalls.append(rec)
        f1s.append(f1)

    t_total = time.perf_counter() - t0
    micro_p = tp_total / (tp_total + fp_total) if (tp_total + fp_total) > 0 else 0.0
    micro_r = tp_total / (tp_total + fn_total) if (tp_total + fn_total) > 0 else 0.0
    micro_f1 = (2 * micro_p * micro_r / (micro_p + micro_r)) if (micro_p + micro_r) > 0 else 0.0

    macro_p = sum(precisions) / len(test_cases)
    macro_r = sum(recalls) / len(test_cases)
    macro_f1 = sum(f1s) / len(test_cases)
    macro_p_defined = (
        sum(precisions_defined) / len(precisions_defined) if precisions_defined else 0.0
    )

    return {
        "mode": mode_name,
        "cases": len(test_cases),
        "macro_precision": round(macro_p, 4),
        "macro_recall": round(macro_r, 4),
        "macro_f1": round(macro_f1, 4),
        "micro_precision": round(micro_p, 4),
        "micro_recall": round(micro_r, 4),
        "micro_f1": round(micro_f1, 4),
        "exact_match_rate": round(exact_matches / len(test_cases), 4),
        "exact_match_cases": exact_matches,
        # Sensitivity of macro-P to the empty-prediction convention.
        "macro_precision_defined_only": round(macro_p_defined, 4),
        "macro_precision_defined_cases": len(precisions_defined),
        "empty_prediction_empty_gold_cases": empty_prediction_empty_gold,
        "empty_prediction_with_gold_cases": empty_prediction_with_gold,
        "total_tp": tp_total,
        "total_fp": fp_total,
        "total_fn": fn_total,
        "latency_ms_per_case": round((t_total / len(test_cases)) * 1000, 2)
    }

res_baseline = eval_detector("L1 Raw Lexical Baseline", baseline_mode=True)
res_gated = eval_detector("L1 Context-Gated Engine (Deterministic)", baseline_mode=False)

print("\n" + "=" * 80)
print("📊 L1 VARIANTS PERFORMANCE (n=101 Test Cases)")
print("=" * 80)
print(f"{'Configuration':<42} | {'Macro-P':<8} | {'Macro-R':<8} | {'Macro-F1':<8} | {'Latency':<8}")
print("-" * 80)
print(f"{res_baseline['mode']:<42} | {res_baseline['macro_precision']:<8.4f} | {res_baseline['macro_recall']:<8.4f} | {res_baseline['macro_f1']:<8.4f} | {res_baseline['latency_ms_per_case']:<6.1f} ms")
print(f"{res_gated['mode']:<42} | {res_gated['macro_precision']:<8.4f} | {res_gated['macro_recall']:<8.4f} | {res_gated['macro_f1']:<8.4f} | {res_gated['latency_ms_per_case']:<6.1f} ms")
print("=" * 80)

# Save results
out_file = Path("evaluation_results/l1_variants_evaluation.json")
out_file.parent.mkdir(parents=True, exist_ok=True)
with open(out_file, "w", encoding="utf-8") as f:
    json.dump({"baseline": res_baseline, "context_gated": res_gated}, f, ensure_ascii=False, indent=2)
print(f"Results saved to: {out_file}")
