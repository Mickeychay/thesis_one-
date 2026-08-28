#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Evaluate L1+L2 Pipeline Results Against Ground Truth
====================================================
Compare detected and validated problems from final_l1_l2.jsonl
against expected_diagnosis in expanded_ground_truth.json

Metrics:
  - Precision: What fraction of detected problems are correct?
  - Recall: What fraction of expected problems were detected?
  - F1: Harmonic mean of precision and recall
  - Per-problem accuracy
  - L2 validation effectiveness

Usage:
    python evaluate_l1l2_results.py
    python evaluate_l1l2_results.py --l1-only  # Evaluate L1-only baseline
"""

import json
import argparse
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Set, Tuple
import sys

# Add repo root to path for imports
repo_root = Path(__file__).parent.parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))


def load_ground_truth(path: str = "data/expanded_ground_truth.json") -> Dict[str, Set[str]]:
    """Load expected problem codes per case from ground truth"""
    with open(path, 'r', encoding='utf-8') as f:
        gt_data = json.load(f)

    expected_by_case = {}
    for case in gt_data.get('cases', []):
        case_id = case.get('case_id', '')
        expected = case.get('expected_diagnosis', {}).get('problem_list', [])
        expected_codes = {p.get('code', '') for p in expected if p.get('code')}
        expected_by_case[case_id] = expected_codes

    return expected_by_case


def load_l1l2_results(path: str = "output/final_l1_l2.jsonl") -> Dict[str, Set[str]]:
    """Load confirmed problem codes per case from L1+L2 output"""
    detected_by_case = {}

    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            case = json.loads(line)
            case_id = case.get('case_id', '')

            # Collect confirmed problems from L2 validation
            confirmed_codes = set()
            for validation in case.get('l2_validated', []):
                if validation.get('is_valid', False):
                    code = validation.get('problem_code', '')
                    if code:
                        confirmed_codes.add(code)

            # Add high-confidence L1 problems (not sent to L2)
            for problem in case.get('l1_high_confidence', []):
                code = problem.get('code', '')
                if code:
                    confirmed_codes.add(code)

            detected_by_case[case_id] = confirmed_codes

    return detected_by_case


def load_l1_only_results(path: str = "output/final_l1_only.jsonl") -> Dict[str, Set[str]]:
    """Load all L1 detected problem codes (baseline without L2 validation)"""
    detected_by_case = {}

    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            case = json.loads(line)
            case_id = case.get('case_id', '')

            # All L1 problems (no filtering by L2)
            all_codes = {p.get('code', '') for p in case.get('l1_problems', []) if p.get('code')}
            detected_by_case[case_id] = all_codes

    return detected_by_case


def calculate_metrics(
    expected: Dict[str, Set[str]],
    detected: Dict[str, Set[str]]
) -> Dict:
    """Calculate precision, recall, F1 per case and overall"""

    case_metrics = []
    all_tp = 0
    all_fp = 0
    all_fn = 0

    # Per-problem code statistics
    problem_stats = defaultdict(lambda: {'tp': 0, 'fp': 0, 'fn': 0})

    for case_id in expected.keys():
        expected_codes = expected.get(case_id, set())
        detected_codes = detected.get(case_id, set())

        tp = len(expected_codes & detected_codes)  # True positives
        fp = len(detected_codes - expected_codes)  # False positives
        fn = len(expected_codes - detected_codes)  # False negatives

        all_tp += tp
        all_fp += fp
        all_fn += fn

        # Per-problem tracking
        for code in (expected_codes & detected_codes):
            problem_stats[code]['tp'] += 1
        for code in (detected_codes - expected_codes):
            problem_stats[code]['fp'] += 1
        for code in (expected_codes - detected_codes):
            problem_stats[code]['fn'] += 1

        # Case-level metrics
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

        case_metrics.append({
            'case_id': case_id,
            'tp': tp,
            'fp': fp,
            'fn': fn,
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'expected_count': len(expected_codes),
            'detected_count': len(detected_codes),
        })

    # Overall metrics
    overall_precision = all_tp / (all_tp + all_fp) if (all_tp + all_fp) > 0 else 0.0
    overall_recall = all_tp / (all_tp + all_fn) if (all_tp + all_fn) > 0 else 0.0
    overall_f1 = 2 * overall_precision * overall_recall / (overall_precision + overall_recall) \
                 if (overall_precision + overall_recall) > 0 else 0.0

    # Per-problem metrics
    problem_metrics = {}
    for code, stats in problem_stats.items():
        tp = stats['tp']
        fp = stats['fp']
        fn = stats['fn']
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        problem_metrics[code] = {
            'tp': tp,
            'fp': fp,
            'fn': fn,
            'precision': prec,
            'recall': rec,
            'f1': f1,
        }

    return {
        'overall': {
            'precision': overall_precision,
            'recall': overall_recall,
            'f1': overall_f1,
            'tp': all_tp,
            'fp': all_fp,
            'fn': all_fn,
            'total_expected': all_tp + all_fn,
            'total_detected': all_tp + all_fp,
        },
        'per_case': case_metrics,
        'per_problem': problem_metrics,
    }


def print_results(metrics: Dict, title: str = "Evaluation Results"):
    """Print evaluation results in readable format"""
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)

    overall = metrics['overall']
    print(f"\n📊 Overall Performance:")
    print(f"  Precision: {overall['precision']:.3f} ({overall['tp']}/{overall['total_detected']} detected are correct)")
    print(f"  Recall:    {overall['recall']:.3f} ({overall['tp']}/{overall['total_expected']} expected were found)")
    print(f"  F1 Score:  {overall['f1']:.3f}")
    print(f"\n  True Positives:  {overall['tp']}")
    print(f"  False Positives: {overall['fp']}")
    print(f"  False Negatives: {overall['fn']}")

    # Per-problem breakdown (top 10 by frequency)
    problem_metrics = metrics['per_problem']
    sorted_problems = sorted(problem_metrics.items(),
                            key=lambda x: x[1]['tp'] + x[1]['fn'],
                            reverse=True)

    print(f"\n🏆 Top 10 Problem Codes (by frequency):")
    print(f"  {'Code':<8} {'Prec':>6} {'Rec':>6} {'F1':>6} {'TP':>4} {'FP':>4} {'FN':>4}")
    print(f"  {'-'*42}")
    for code, stats in sorted_problems[:10]:
        print(f"  {code:<8} {stats['precision']:>6.3f} {stats['recall']:>6.3f} "
              f"{stats['f1']:>6.3f} {stats['tp']:>4} {stats['fp']:>4} {stats['fn']:>4}")

    # Cases with perfect F1
    perfect_cases = [c for c in metrics['per_case'] if c['f1'] == 1.0]
    print(f"\n✅ Perfect Cases (F1=1.0): {len(perfect_cases)}/{len(metrics['per_case'])}")

    # Cases with zero F1
    zero_cases = [c for c in metrics['per_case'] if c['f1'] == 0.0]
    if zero_cases:
        print(f"\n❌ Failed Cases (F1=0.0): {len(zero_cases)}")
        for case in zero_cases[:5]:
            print(f"  {case['case_id']}: expected={case['expected_count']}, "
                  f"detected={case['detected_count']}")

    # Average per-case metrics
    avg_precision = sum(c['precision'] for c in metrics['per_case']) / len(metrics['per_case'])
    avg_recall = sum(c['recall'] for c in metrics['per_case']) / len(metrics['per_case'])
    avg_f1 = sum(c['f1'] for c in metrics['per_case']) / len(metrics['per_case'])

    print(f"\n📈 Average Per-Case Metrics:")
    print(f"  Avg Precision: {avg_precision:.3f}")
    print(f"  Avg Recall:    {avg_recall:.3f}")
    print(f"  Avg F1:        {avg_f1:.3f}")


def compare_l1_vs_l1l2(
    l1_metrics: Dict,
    l1l2_metrics: Dict
):
    """Compare L1-only baseline against L1+L2 pipeline"""
    print("\n" + "=" * 80)
    print("📊 L1-Only vs L1+L2 Comparison")
    print("=" * 80)

    l1_overall = l1_metrics['overall']
    l1l2_overall = l1l2_metrics['overall']

    print(f"\n{'Metric':<20} {'L1-Only':>12} {'L1+L2':>12} {'Change':>12}")
    print(f"{'-'*60}")

    metrics_to_compare = ['precision', 'recall', 'f1', 'tp', 'fp', 'fn']
    for metric in metrics_to_compare:
        l1_val = l1_overall[metric]
        l1l2_val = l1l2_overall[metric]

        if isinstance(l1_val, float):
            change = l1l2_val - l1_val
            print(f"{metric.capitalize():<20} {l1_val:>12.3f} {l1l2_val:>12.3f} {change:>+12.3f}")
        else:
            change = l1l2_val - l1_val
            print(f"{metric.upper():<20} {l1_val:>12} {l1l2_val:>12} {change:>+12}")

    # Key insights
    print(f"\n💡 Key Insights:")

    precision_gain = l1l2_overall['precision'] - l1_overall['precision']
    if precision_gain > 0:
        print(f"  ✅ L2 validation improved precision by {precision_gain:+.3f}")
        print(f"     ({l1_overall['fp']} → {l1l2_overall['fp']} false positives)")

    recall_change = l1l2_overall['recall'] - l1_overall['recall']
    if abs(recall_change) < 0.01:
        print(f"  ✅ Recall maintained ({l1l2_overall['recall']:.3f})")
    elif recall_change < 0:
        print(f"  ⚠️  Recall decreased by {recall_change:.3f}")

    f1_gain = l1l2_overall['f1'] - l1_overall['f1']
    if f1_gain > 0:
        print(f"  ✅ Overall F1 improved by {f1_gain:+.3f}")

    # FP reduction rate
    if l1_overall['fp'] > 0:
        fp_reduction = (l1_overall['fp'] - l1l2_overall['fp']) / l1_overall['fp']
        print(f"  📉 False positive reduction: {fp_reduction:.1%}")


def main():
    parser = argparse.ArgumentParser(description='Evaluate L1+L2 Pipeline Results')
    parser.add_argument('--ground-truth', default='data/expanded_ground_truth.json',
                       help='Path to ground truth file')
    parser.add_argument('--l1l2-results', default='output/final_l1_l2.jsonl',
                       help='Path to L1+L2 results file')
    parser.add_argument('--l1-results', default='output/final_l1_only.jsonl',
                       help='Path to L1-only results file')
    parser.add_argument('--l1-only', action='store_true',
                       help='Evaluate L1-only baseline')
    parser.add_argument('--compare', action='store_true',
                       help='Compare L1-only vs L1+L2')
    parser.add_argument('--output-json', default='output/evaluation_results.json',
                       help='Save results to JSON file')

    args = parser.parse_args()

    # Load ground truth
    print("📂 Loading ground truth...")
    expected = load_ground_truth(args.ground_truth)
    print(f"   Loaded {len(expected)} cases with expected diagnoses")

    if args.l1_only or args.compare:
        # Evaluate L1-only baseline
        print("\n📂 Loading L1-only results...")
        l1_detected = load_l1_only_results(args.l1_results)
        print(f"   Loaded {len(l1_detected)} cases with L1 detections")

        print("\n🔍 Evaluating L1-Only Baseline...")
        l1_metrics = calculate_metrics(expected, l1_detected)
        print_results(l1_metrics, title="L1-Only Baseline Results")

    if not args.l1_only:
        # Evaluate L1+L2 pipeline
        print("\n📂 Loading L1+L2 results...")
        l1l2_detected = load_l1l2_results(args.l1l2_results)
        print(f"   Loaded {len(l1l2_detected)} cases with L1+L2 detections")

        print("\n🔍 Evaluating L1+L2 Pipeline...")
        l1l2_metrics = calculate_metrics(expected, l1l2_detected)
        print_results(l1l2_metrics, title="L1+L2 Pipeline Results")

    if args.compare:
        compare_l1_vs_l1l2(l1_metrics, l1l2_metrics)

    # Save to JSON
    if args.output_json and not args.l1_only:
        output_data = {
            'metadata': {
                'ground_truth_path': args.ground_truth,
                'l1l2_results_path': args.l1l2_results,
                'total_cases': len(expected),
            },
            'l1l2_metrics': l1l2_metrics,
        }

        if args.compare:
            output_data['l1_metrics'] = l1_metrics
            output_data['comparison'] = {
                'precision_gain': l1l2_metrics['overall']['precision'] - l1_metrics['overall']['precision'],
                'recall_change': l1l2_metrics['overall']['recall'] - l1_metrics['overall']['recall'],
                'f1_gain': l1l2_metrics['overall']['f1'] - l1_metrics['overall']['f1'],
                'fp_reduction': l1_metrics['overall']['fp'] - l1l2_metrics['overall']['fp'],
            }

        Path(args.output_json).parent.mkdir(parents=True, exist_ok=True)
        with open(args.output_json, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        print(f"\n💾 Results saved to: {args.output_json}")

    print("\n" + "=" * 80)
    print("✅ Evaluation Complete!")
    print("=" * 80)


if __name__ == "__main__":
    main()
