#!/usr/bin/env python3
"""
Build improved detection cache (v4) with applied context fixes.

Applies 3 fixes to v3 baseline:
1. 02XX/07XX context validation
2. 16XX semantic over-detection filtering
3. 14XX healthcare barrier distinction

Runs on 101 test cases, outputs metrics and comparison.
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

# Import the detector and context rules
import sys
sys.path.insert(0, str(Path(__file__).parent))

from h2l.detector import H2LDetectorV3
from h2l.context_rules_enhanced import EnhancedContextRules


class V4ImprovedWrapper:
    """Wraps V3 detector with enhanced context rules applied post-detection."""

    def __init__(self):
        self.detector = H2LDetectorV3(enable_l2=False)

    def apply_context_fixes(self, detected: List[Dict], text: str) -> Tuple[List[Dict], Dict]:
        """
        Apply enhanced context rules to filter/adjust detected problems.

        Returns:
            (filtered_results, fixes_applied: {code -> reason})
        """
        filtered = []
        fixes_applied = {}

        for problem in detected:
            code = problem.get('code', '')

            # Apply comprehensive validation
            is_valid, reasons = EnhancedContextRules.comprehensive_validation(text, code)

            if is_valid:
                filtered.append(problem)
            else:
                # Problem failed validation - record what would be filtered
                reason_str = ' | '.join(reasons) if reasons else 'Context validation failed'
                fixes_applied[code] = reason_str

        return filtered, fixes_applied

    def detect_case(self, case_desc: str) -> Tuple[List[Dict], Dict]:
        """
        Detect problems with context fixes applied.

        Returns:
            (filtered_problems, metadata: {original_count, filtered_count, fp_fixed, codes_filtered})
        """
        # Get v3 baseline
        v3_results = self.detector.detect_problems(case_desc, use_l2=True)

        # Apply context fixes
        v4_results, fixes = self.apply_context_fixes(v3_results, case_desc)

        metadata = {
            'original_count': len(v3_results),
            'filtered_count': len(v4_results),
            'fp_fixed': len(v3_results) - len(v4_results),
            'codes_filtered': list(fixes.keys()),
            'fix_reasons': fixes,
        }

        return v4_results, metadata


def load_ground_truth(path: str) -> Tuple[Dict, Dict]:
    """Load ground truth and create test case lookup."""
    with open(path) as f:
        data = json.load(f)

    test_cases_by_id = {}
    for case in data['cases']:
        if case.get('split') == 'test':
            test_cases_by_id[case['case_id']] = case

    return data, test_cases_by_id


def extract_codes_from_case(case: Dict) -> set:
    """Extract expected problem codes from ground truth case."""
    codes = set()
    for problem in case.get('expected_diagnosis', {}).get('problem_list', []):
        code = problem.get('code', '')
        if code:
            codes.add(code)
    return codes


def calculate_metrics(
    v3_results: Dict,
    v4_results: Dict,
    ground_truth_cases: Dict,
) -> Dict:
    """
    Calculate detailed metrics comparing v3 (baseline) vs v4 (improved).

    Metrics:
    - Overall: precision, recall, F1
    - Per-category metrics
    - FP reduction by category (02XX, 14XX, 16XX)
    """

    metrics = {
        'overall_v3': {'tp': 0, 'fp': 0, 'fn': 0, 'precision': 0, 'recall': 0, 'f1': 0},
        'overall_v4': {'tp': 0, 'fp': 0, 'fn': 0, 'precision': 0, 'recall': 0, 'f1': 0},
        'per_category_v3': defaultdict(lambda: {'tp': 0, 'fp': 0, 'fn': 0}),
        'per_category_v4': defaultdict(lambda: {'tp': 0, 'fp': 0, 'fn': 0}),
        'fp_reduction': {
            '02xx': {'v3_fp': 0, 'v4_fp': 0, 'reduction': 0, 'pct_reduction': 0},
            '07xx': {'v3_fp': 0, 'v4_fp': 0, 'reduction': 0, 'pct_reduction': 0},
            '14xx': {'v3_fp': 0, 'v4_fp': 0, 'reduction': 0, 'pct_reduction': 0},
            '16xx': {'v3_fp': 0, 'v4_fp': 0, 'reduction': 0, 'pct_reduction': 0},
        }
    }

    # Process each test case
    for case_id, case in ground_truth_cases.items():
        expected_codes = extract_codes_from_case(case)

        # Get v3 and v4 predictions
        v3_case_results = v3_results.get(case_id, {}).get('detected_problems', [])
        v4_case_results = v4_results.get(case_id, {}).get('detected_problems', [])

        v3_detected = {p['code'] for p in v3_case_results if p.get('code')}
        v4_detected = {p['code'] for p in v4_case_results if p.get('code')}

        # Calculate TP, FP, FN for both versions
        for version, detected in [('v3', v3_detected), ('v4', v4_detected)]:
            tp = len(detected & expected_codes)
            fp = len(detected - expected_codes)
            fn = len(expected_codes - detected)

            metrics[f'overall_{version}']['tp'] += tp
            metrics[f'overall_{version}']['fp'] += fp
            metrics[f'overall_{version}']['fn'] += fn

            # Per-category tracking
            for code in detected:
                category = code[:2]
                if code in expected_codes:
                    metrics[f'per_category_{version}'][category]['tp'] += 1
                else:
                    metrics[f'per_category_{version}'][category]['fp'] += 1
                    # Track FP reduction for key categories
                    if version == 'v3' and category in ['02', '07', '14', '16']:
                        cat_key = category.lower() + 'xx'
                        metrics['fp_reduction'][cat_key]['v3_fp'] += 1
                    elif version == 'v4' and category in ['02', '07', '14', '16']:
                        cat_key = category.lower() + 'xx'
                        metrics['fp_reduction'][cat_key]['v4_fp'] += 1

            for code in expected_codes - detected:
                category = code[:2]
                metrics[f'per_category_{version}'][category]['fn'] += 1

    # Calculate precision, recall, F1 for overall
    for version in ['v3', 'v4']:
        key = f'overall_{version}'
        tp = metrics[key]['tp']
        fp = metrics[key]['fp']
        fn = metrics[key]['fn']

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

        metrics[key]['precision'] = precision
        metrics[key]['recall'] = recall
        metrics[key]['f1'] = f1

    # Calculate FP reduction percentages
    for cat_key in metrics['fp_reduction']:
        v3_fp = metrics['fp_reduction'][cat_key]['v3_fp']
        v4_fp = metrics['fp_reduction'][cat_key]['v4_fp']
        reduction = v3_fp - v4_fp
        metrics['fp_reduction'][cat_key]['reduction'] = reduction
        if v3_fp > 0:
            metrics['fp_reduction'][cat_key]['pct_reduction'] = (reduction / v3_fp) * 100

    return metrics


def run_v4_ablation(test_cases: Dict, output_dir: str = 'ablation_results'):
    """Run full V4 ablation study on test set."""

    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    print("\n" + "="*70)
    print("V4 IMPROVED DETECTION ABLATION STUDY")
    print("="*70)

    wrapper = V4ImprovedWrapper()

    v4_results_by_case = {}
    fix_stats = defaultdict(int)
    codes_filtered_count = defaultdict(int)

    print(f"\nProcessing {len(test_cases)} test cases...")
    start_time = time.time()

    for i, (case_id, case) in enumerate(test_cases.items(), 1):
        if i % 20 == 0:
            print(f"  [{i}/{len(test_cases)}] {case_id}")

        case_desc = case.get('case_description', '')
        if not case_desc:
            continue

        detected, metadata = wrapper.detect_case(case_desc)

        v4_results_by_case[case_id] = {
            'case_id': case_id,
            'detected_problems': detected,
            'metadata': metadata,
        }

        # Accumulate fix statistics
        for code, reason in metadata.get('fix_reasons', {}).items():
            codes_filtered_count[code] += 1
            reason_type = reason.split(':')[0] if ':' in reason else reason.split('|')[0].strip()
            fix_stats[reason_type] += 1

    elapsed = time.time() - start_time
    print(f"\n✓ Processed {len(test_cases)} cases in {elapsed:.1f}s")

    # Load v3 baseline from cache
    print("\nLoading v3 baseline from cache...")
    with open(output_path / 'detection_cache_v3_filtered.json') as f:
        v3_cache = json.load(f)

    v3_results_by_case = {}
    for model_key, cases_list in v3_cache.get('per_case', {}).items():
        if isinstance(cases_list, list):
            for case_data in cases_list:
                case_id = case_data.get('case_id')
                v3_results_by_case[case_id] = case_data

    print(f"✓ Loaded {len(v3_results_by_case)} v3 baseline results")

    # Calculate metrics
    print("\nCalculating metrics...")
    metrics = calculate_metrics(v3_results_by_case, v4_results_by_case, test_cases)

    # Save v4 cache
    cache_output = {
        'metadata': {
            'created_at': time.time(),
            'version': 4,
            'baseline': 'detection_cache_v3_filtered.json',
            'test_cases': len(test_cases),
            'fixes_applied': {
                '02xx_context': 'Parent-child vs caregiver burden distinction',
                '16xx_semantic': 'Substance abuse active indicator requirement',
                '14xx_healthcare': 'Healthcare barrier vs medical condition distinction',
            }
        },
        'per_case': {'h2l/typhoon2-8b-instruct:latest': list(v4_results_by_case.values())},
        'metrics': metrics,
        'fix_statistics': dict(fix_stats),
        'codes_filtered_summary': dict(codes_filtered_count),
    }

    cache_file = output_path / 'detection_cache_v4_improved.json'
    with open(cache_file, 'w', encoding='utf-8') as f:
        json.dump(cache_output, f, indent=2, ensure_ascii=False)
    print(f"\n✓ Saved v4 cache to {cache_file}")

    # Print detailed results
    print("\n" + "="*70)
    print("RESULTS SUMMARY")
    print("="*70)

    print("\n📊 OVERALL PERFORMANCE")
    print(f"\n  V3 (Baseline):")
    print(f"    Precision: {metrics['overall_v3']['precision']:.3f}")
    print(f"    Recall:    {metrics['overall_v3']['recall']:.3f}")
    print(f"    F1:        {metrics['overall_v3']['f1']:.3f}")
    print(f"    TP/FP/FN:  {metrics['overall_v3']['tp']}/{metrics['overall_v3']['fp']}/{metrics['overall_v3']['fn']}")

    print(f"\n  V4 (Improved):")
    print(f"    Precision: {metrics['overall_v4']['precision']:.3f}")
    print(f"    Recall:    {metrics['overall_v4']['recall']:.3f}")
    print(f"    F1:        {metrics['overall_v4']['f1']:.3f}")
    print(f"    TP/FP/FN:  {metrics['overall_v4']['tp']}/{metrics['overall_v4']['fp']}/{metrics['overall_v4']['fn']}")

    precision_delta = metrics['overall_v4']['precision'] - metrics['overall_v3']['precision']
    recall_delta = metrics['overall_v4']['recall'] - metrics['overall_v3']['recall']
    f1_delta = metrics['overall_v4']['f1'] - metrics['overall_v3']['f1']

    print(f"\n  Δ (V4 - V3):")
    print(f"    Precision: {precision_delta:+.3f}")
    print(f"    Recall:    {recall_delta:+.3f}")
    print(f"    F1:        {f1_delta:+.3f}")
    print(f"    FP reduced: {metrics['overall_v3']['fp'] - metrics['overall_v4']['fp']}")

    print("\n🎯 FALSE POSITIVE REDUCTION BY CATEGORY")
    for cat_key in ['02xx', '07xx', '14xx', '16xx']:
        fp_data = metrics['fp_reduction'][cat_key]
        print(f"\n  {cat_key.upper()}:")
        print(f"    V3 FP: {fp_data['v3_fp']}")
        print(f"    V4 FP: {fp_data['v4_fp']}")
        print(f"    Reduction: {fp_data['reduction']} ({fp_data['pct_reduction']:.0f}%)")

    print("\n" + "="*70)

    return metrics, v4_results_by_case


if __name__ == '__main__':
    # Load ground truth test set
    ground_truth_path = 'data/expanded_ground_truth.json'
    _, test_cases = load_ground_truth(ground_truth_path)

    print(f"\nLoaded {len(test_cases)} test cases")

    # Run v4 ablation
    metrics, results = run_v4_ablation(test_cases)

    print("\n✅ Complete! Results saved to ablation_results/detection_cache_v4_improved.json")
