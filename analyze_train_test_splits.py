#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dataset Split & Distribution Analysis: Train vs. Test
"""

import json
from pathlib import Path
from collections import Counter
from h2l.detector import H2LDetectorV3, codes_refer_to_same_problem

gt_path = Path("data/expanded_ground_truth.json")
with open(gt_path, "r", encoding="utf-8") as f:
    gt_data = json.load(f)

cases = gt_data.get("cases", gt_data)
train_cases = [c for c in cases if c.get("split") == "train"]
test_cases = [c for c in cases if c.get("split") == "test"]

print("=" * 85)
print("📊 COMPREHENSIVE DATASET ANALYSIS: TRAIN VS. TEST SPLITS")
print("=" * 85)
print(f"Total Cases: {len(cases)}")
print(f"  - Train Split: {len(train_cases)} cases ({len(train_cases)/len(cases)*100:.1f}%)")
print(f"  - Test Split:  {len(test_cases)} cases ({len(test_cases)/len(cases)*100:.1f}%)")
print("-" * 85)

def analyze_split_characteristics(split_name, split_cases):
    complexities = Counter(c.get("complexity", "unknown") for c in split_cases)
    polarities = Counter(c.get("polarity_type", "unknown") for c in split_cases)
    
    cats = []
    for c in split_cases:
        cat_val = c.get("category", "unknown")
        if isinstance(cat_val, list):
            cats.extend(cat_val)
        else:
            cats.append(str(cat_val))
    categories = Counter(cats)
    
    char_lengths = [len(c.get("case_description", "")) for c in split_cases]
    
    all_codes = []
    codes_per_case = []
    for c in split_cases:
        diag = c.get("expected_diagnosis", {})
        plist = diag.get("problem_list", []) if isinstance(diag, dict) else []
        codes = [item.get("code") for item in plist if isinstance(item, dict) and "code" in item]
        all_codes.extend(codes)
        codes_per_case.append(len(codes))
        
    unique_codes = set(all_codes)
    avg_codes = sum(codes_per_case) / max(1, len(split_cases))
    avg_chars = sum(char_lengths) / max(1, len(split_cases))
    
    return {
        "name": split_name,
        "count": len(split_cases),
        "complexities": dict(complexities),
        "polarities": dict(polarities),
        "top_categories": categories.most_common(5),
        "unique_problem_codes": len(unique_codes),
        "avg_problems_per_case": round(avg_codes, 2),
        "avg_char_length": round(avg_chars, 1)
    }

train_stats = analyze_split_characteristics("Train Split", train_cases)
test_stats = analyze_split_characteristics("Test Split", test_cases)

print(f"\n1. 📈 Distribution Comparison:")
print(f"{'Metric / Feature':<35} | {'Train Split (n=125)':<22} | {'Test Split (n=101)':<22}")
print("-" * 85)
print(f"{'Unique Problem Codes':<35} | {train_stats['unique_problem_codes']:<22} | {test_stats['unique_problem_codes']:<22}")
print(f"{'Avg Problems / Case':<35} | {train_stats['avg_problems_per_case']:<22} | {test_stats['avg_problems_per_case']:<22}")
print(f"{'Avg Character Length':<35} | {train_stats['avg_char_length']:<22} | {test_stats['avg_char_length']:<22}")

print("\n2. 🧩 Complexity Level Breakdown:")
all_comp_keys = sorted(set(train_stats['complexities'].keys()) | set(test_stats['complexities'].keys()))
for comp in all_comp_keys:
    tr_val = train_stats['complexities'].get(comp, 0)
    te_val = test_stats['complexities'].get(comp, 0)
    print(f"   - {comp:<20}: Train={tr_val} ({tr_val/125*100:.1f}%) | Test={te_val} ({te_val/101*100:.1f}%)")

print("\n3. ⚡ Polarity & Adversarial Type Breakdown:")
all_pol_keys = sorted(set(train_stats['polarities'].keys()) | set(test_stats['polarities'].keys()))
for pol in all_pol_keys:
    tr_val = train_stats['polarities'].get(pol, 0)
    te_val = test_stats['polarities'].get(pol, 0)
    print(f"   - {pol:<25}: Train={tr_val} ({tr_val/125*100:.1f}%) | Test={te_val} ({te_val/101*100:.1f}%)")

# 4. Evaluation of L1 Baseline vs Context-Gated on Train vs Test
detector = H2LDetectorV3(enable_l2=False)

def eval_split(split_name, cases_list, baseline_mode):
    tp_tot, fp_tot, fn_tot = 0, 0, 0
    precisions, recalls, f1s = [], [], []
    # Sensitivity of macro-P to the empty-prediction convention; see the note at
    # the precision computation below.
    precisions_defined = []
    empty_pred_empty_gold = 0
    empty_pred_with_gold = 0
    
    for case in cases_list:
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

        # Per-case precision is undefined when a variant predicts nothing. This
        # awards 1.0 when gold is also empty, i.e. full credit for staying silent
        # on a true negative, which inflates macro-P for whichever variant is more
        # conservative. Measured on the test split it moves the L1 improvement from
        # +78.1% to +81.9% — a 3.8-point artefact, so the headline effect survives,
        # but the convention has to be stated rather than left implicit.
        #
        # Kept as-is so this script stays comparable with
        # evaluation_results/l1_variants_evaluation.json, which reports the same
        # convention. The alternative average, restricted to cases where precision
        # is defined, is computed alongside and emitted as
        # macro_precision_defined_only — see evaluate_l1_variants.py, which does
        # the same. Report both; do not silently switch between them.
        prec = tp / len(pred_codes) if pred_codes else (1.0 if not gold_codes else 0.0)
        rec = tp / len(gold_codes) if gold_codes else 1.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

        if pred_codes:
            precisions_defined.append(tp / len(pred_codes))
        elif gold_codes:
            empty_pred_with_gold += 1
        else:
            empty_pred_empty_gold += 1
        
        tp_tot += tp
        fp_tot += fp
        fn_tot += fn
        precisions.append(prec)
        recalls.append(rec)
        f1s.append(f1)
        
    macro_p = sum(precisions) / len(cases_list)
    macro_r = sum(recalls) / len(cases_list)
    macro_f1 = sum(f1s) / len(cases_list)
    macro_p_defined = (
        sum(precisions_defined) / len(precisions_defined) if precisions_defined else 0.0
    )

    return {
        "split": split_name,
        "macro_p": round(macro_p, 4),
        "macro_r": round(macro_r, 4),
        # Same metric without the free 1.0 for staying silent, so the
        # convention's contribution is visible instead of baked in.
        "macro_p_defined_only": round(macro_p_defined, 4),
        "macro_p_defined_cases": len(precisions_defined),
        "empty_prediction_empty_gold_cases": empty_pred_empty_gold,
        "empty_prediction_with_gold_cases": empty_pred_with_gold,
        "macro_f1": round(macro_f1, 4),
        "tp": tp_tot,
        "fp": fp_tot,
        "fn": fn_tot
    }

train_raw = eval_split("Train", train_cases, baseline_mode=True)
train_gated = eval_split("Train", train_cases, baseline_mode=False)
test_raw = eval_split("Test", test_cases, baseline_mode=True)
test_gated = eval_split("Test", test_cases, baseline_mode=False)

print("\n" + "=" * 85)
print("🎯 GENERALIZATION ANALYSIS: TRAIN VS. TEST PERFORMANCE")
print("=" * 85)
print(f"{'Configuration':<35} | {'Split':<7} | {'Macro-P':<8} | {'Macro-R':<8} | {'Macro-F1':<8} | {'FPs':<6}")
print("-" * 85)
print(f"{'L1 Raw Baseline':<35} | {'Train':<7} | {train_raw['macro_p']:<8.4f} | {train_raw['macro_r']:<8.4f} | {train_raw['macro_f1']:<8.4f} | {train_raw['fp']:<6}")
print(f"{'L1 Context-Gated (Deterministic)':<35} | {'Train':<7} | {train_gated['macro_p']:<8.4f} | {train_gated['macro_r']:<8.4f} | {train_gated['macro_f1']:<8.4f} | {train_gated['fp']:<6}")
print("-" * 85)
print(f"{'L1 Raw Baseline':<35} | {'Test':<7} | {test_raw['macro_p']:<8.4f} | {test_raw['macro_r']:<8.4f} | {test_raw['macro_f1']:<8.4f} | {test_raw['fp']:<6}")
print(f"{'L1 Context-Gated (Deterministic)':<35} | {'Test':<7} | {test_gated['macro_p']:<8.4f} | {test_gated['macro_r']:<8.4f} | {test_gated['macro_f1']:<8.4f} | {test_gated['fp']:<6}")
print("=" * 85)

out_path = Path("evaluation_results/train_test_split_analysis.json")
out_path.parent.mkdir(parents=True, exist_ok=True)
summary_data = {
    "train_split": train_stats,
    "test_split": test_stats,
    "performance_comparison": {
        "train_raw": train_raw,
        "train_context_gated": train_gated,
        "test_raw": test_raw,
        "test_context_gated": test_gated
    }
}
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(summary_data, f, ensure_ascii=False, indent=2)
print(f"Dataset split analysis saved to: {out_path}")
