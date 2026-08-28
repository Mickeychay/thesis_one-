#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Qualitative Case Study Analysis
================================
Select interesting cases for thesis qualitative analysis
"""

import json
from typing import Dict, List, Tuple
from pathlib import Path


def load_evaluation_results(path: str = "output/evaluation_results.json") -> Dict:
    """Load evaluation results"""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_l1l2_results(path: str = "output/final_l1_l2.jsonl") -> Dict[str, Dict]:
    """Load L1+L2 pipeline results"""
    results = {}
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            case = json.loads(line)
            results[case['case_id']] = case
    return results


def load_ground_truth(path: str = "data/expanded_ground_truth.json") -> Dict:
    """Load ground truth"""
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Convert list to dict for easier access
    if isinstance(data.get('cases'), list):
        cases_dict = {case['case_id']: case for case in data['cases']}
        data['cases'] = cases_dict

    return data


def select_interesting_cases(eval_results: Dict, l1l2_results: Dict) -> Dict[str, List[str]]:
    """
    Select interesting cases for qualitative analysis

    Categories:
    1. Perfect detection (F1 = 1.0)
    2. Total failure (F1 = 0.0)
    3. L2 rejected false positives (high improvement)
    4. Edge cases with good L2 reasoning
    5. Challenging cases where both struggled
    """

    per_case = eval_results['l1l2_metrics']['per_case']

    categories = {
        'perfect': [],
        'total_failure': [],
        'high_precision': [],
        'high_recall': [],
        'balanced': [],
        'l2_saved': [],  # Cases where L2 made significant improvement
    }

    for case in per_case:
        case_id = case['case_id']
        f1 = case['f1']
        precision = case['precision']
        recall = case['recall']

        # Perfect cases
        if f1 >= 0.99:
            categories['perfect'].append(case_id)

        # Total failure
        elif f1 == 0.0:
            categories['total_failure'].append(case_id)

        # High precision (few false positives)
        elif precision >= 0.8 and f1 > 0.5:
            categories['high_precision'].append(case_id)

        # High recall (found most problems)
        elif recall >= 0.8 and f1 > 0.5:
            categories['high_recall'].append(case_id)

        # Balanced (both > 0.5)
        elif precision > 0.5 and recall > 0.5:
            categories['balanced'].append(case_id)

    # Find cases where L2 made significant improvement
    l1_per_case = eval_results['l1_metrics']['per_case']
    l1_map = {c['case_id']: c for c in l1_per_case}

    for case in per_case:
        case_id = case['case_id']
        l1_case = l1_map.get(case_id)
        if l1_case:
            precision_gain = case['precision'] - l1_case['precision']
            if precision_gain >= 0.1:  # At least 10% precision gain
                categories['l2_saved'].append(case_id)

    return categories


def analyze_l2_rejections(case_id: str, l1l2_result: Dict, ground_truth: Dict) -> Dict:
    """Analyze what L2 rejected and why"""

    # Get expected problems
    gt_case = ground_truth['cases'][case_id]
    expected = set()
    if 'expected_diagnosis' in gt_case and 'problem_list' in gt_case['expected_diagnosis']:
        expected = set(p['code'] for p in gt_case['expected_diagnosis']['problem_list'])

    # Find rejected problems (in L1 but not validated by L2)
    l1_codes = set()
    for prob in l1l2_result.get('l1_problems', []):
        l1_codes.add(prob['code'])

    l2_codes = set()
    for prob in l1l2_result.get('l2_validated', []):
        if prob.get('is_valid', False):
            l2_codes.add(prob['problem_code'])

    rejected = l1_codes - l2_codes

    analysis = {
        'rejected_count': len(rejected),
        'rejected_codes': list(rejected),
        'were_correct_rejections': [],
        'were_wrong_rejections': [],
    }

    for code in rejected:
        if code not in expected:
            analysis['were_correct_rejections'].append(code)
        else:
            analysis['were_wrong_rejections'].append(code)

    return analysis


def generate_case_study(
    case_id: str,
    l1l2_result: Dict,
    ground_truth: Dict,
    eval_metrics: Dict,
    category: str
) -> Dict:
    """Generate detailed case study"""

    gt_case = ground_truth['cases'][case_id]

    # Get L2 validations (only validated ones)
    l2_problems = [p for p in l1l2_result.get('l2_validated', []) if p.get('is_valid', False)]

    # Expected vs detected
    # Ground truth has 'expected_diagnosis' -> 'problem_list' with 'code' field
    expected = set()
    if 'expected_diagnosis' in gt_case and 'problem_list' in gt_case['expected_diagnosis']:
        expected = set(p['code'] for p in gt_case['expected_diagnosis']['problem_list'])

    detected = set(p['problem_code'] for p in l2_problems)

    tp = expected & detected
    fp = detected - expected
    fn = expected - detected

    # Analyze L2 rejections
    rejection_analysis = analyze_l2_rejections(case_id, l1l2_result, ground_truth)

    return {
        'case_id': case_id,
        'category': category,
        'narrative': gt_case.get('case_description', gt_case.get('narrative', '')),
        'metrics': {
            'precision': eval_metrics['precision'],
            'recall': eval_metrics['recall'],
            'f1': eval_metrics['f1'],
        },
        'expected_problems': list(expected),
        'detected_problems': list(detected),
        'true_positives': list(tp),
        'false_positives': list(fp),
        'false_negatives': list(fn),
        'l2_rejections': rejection_analysis,
        'l2_sample_validations': [
            {
                'code': p['problem_code'],
                'confidence': p.get('confidence', 'N/A'),
                'reasoning': p.get('reasoning', '')[:200] + '...' if p.get('reasoning', '') else ''
            }
            for p in l2_problems[:3]  # First 3 validations
        ]
    }


def main():
    print("📊 Qualitative Case Study Analysis")
    print("=" * 80)

    # Load data
    print("\n📂 Loading data...")
    eval_results = load_evaluation_results()
    l1l2_results = load_l1l2_results()
    ground_truth = load_ground_truth()

    # Select interesting cases
    print("\n🔍 Selecting interesting cases...")
    categories = select_interesting_cases(eval_results, l1l2_results)

    print("\nCase Categories:")
    for cat, cases in categories.items():
        print(f"  {cat}: {len(cases)} cases")

    # Select representatives from each category
    case_studies = []

    # Get per-case metrics map
    per_case_map = {c['case_id']: c for c in eval_results['l1l2_metrics']['per_case']}

    # Perfect cases (up to 2)
    for case_id in categories['perfect'][:2]:
        if case_id in l1l2_results and case_id in per_case_map:
            study = generate_case_study(
                case_id,
                l1l2_results[case_id],
                ground_truth,
                per_case_map[case_id],
                'Perfect Detection'
            )
            case_studies.append(study)

    # High precision (2 cases)
    for case_id in categories['high_precision'][:2]:
        if case_id in l1l2_results and case_id in per_case_map:
            study = generate_case_study(
                case_id,
                l1l2_results[case_id],
                ground_truth,
                per_case_map[case_id],
                'High Precision'
            )
            case_studies.append(study)

    # L2 saved (2 cases where L2 made big improvement)
    for case_id in categories['l2_saved'][:2]:
        if case_id in l1l2_results and case_id in per_case_map:
            study = generate_case_study(
                case_id,
                l1l2_results[case_id],
                ground_truth,
                per_case_map[case_id],
                'L2 Improvement'
            )
            case_studies.append(study)

    # Balanced (2 cases)
    for case_id in categories['balanced'][:2]:
        if case_id in l1l2_results and case_id in per_case_map:
            study = generate_case_study(
                case_id,
                l1l2_results[case_id],
                ground_truth,
                per_case_map[case_id],
                'Balanced Performance'
            )
            case_studies.append(study)

    # Total failure (2 cases to show limitations)
    for case_id in categories['total_failure'][:2]:
        if case_id in l1l2_results and case_id in per_case_map:
            study = generate_case_study(
                case_id,
                l1l2_results[case_id],
                ground_truth,
                per_case_map[case_id],
                'Total Failure'
            )
            case_studies.append(study)

    print(f"\n✅ Generated {len(case_studies)} case studies")

    # Save results
    output = {
        'summary': {
            'total_cases_analyzed': len(case_studies),
            'categories': {k: len(v) for k, v in categories.items()},
        },
        'case_studies': case_studies
    }

    output_path = Path("output/qualitative_case_studies.json")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n💾 Saved to: {output_path}")

    # Print summary
    print("\n" + "=" * 80)
    print("CASE STUDY SUMMARY")
    print("=" * 80)

    for i, study in enumerate(case_studies, 1):
        print(f"\n{i}. {study['case_id']} - {study['category']}")
        print(f"   Precision: {study['metrics']['precision']:.3f}")
        print(f"   Recall: {study['metrics']['recall']:.3f}")
        print(f"   F1: {study['metrics']['f1']:.3f}")
        print(f"   TP: {len(study['true_positives'])}, FP: {len(study['false_positives'])}, FN: {len(study['false_negatives'])}")

        if study['l2_rejections']['rejected_count'] > 0:
            correct = len(study['l2_rejections']['were_correct_rejections'])
            wrong = len(study['l2_rejections']['were_wrong_rejections'])
            print(f"   L2 Rejections: {correct} correct, {wrong} wrong")


if __name__ == "__main__":
    main()
