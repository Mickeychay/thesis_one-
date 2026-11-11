#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build Detection Tables for Thesis Chapter 4-5
==============================================

Generates 3 CSV tables comparing L1-only vs L1+L2 detection:
1. detection_accuracy_v2.csv - P/R/F1 by category with improvement
2. keyword_reduction_summary.csv - keyword counts before/after by category
3. detection_examples_comparison.csv - 6 test cases showing before/after

Usage:
    python scripts/build_detection_tables.py
    python scripts/build_detection_tables.py --format csv --output-dir tables/
    python scripts/build_detection_tables.py --baseline ablation_results/baseline_results.csv
"""

import json
import argparse
import csv
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict
from dataclasses import dataclass


@dataclass
class DetectionMetrics:
    """Detection metrics for a single case or aggregate"""
    precision: float
    recall: float
    f1: float
    n_cases: int = 1

    @classmethod
    def from_csv_row(cls, row: Dict[str, str]):
        """Create from CSV row"""
        return cls(
            precision=float(row.get('P@5', 0)),
            recall=float(row.get('R@5', 0)),
            f1=float(row.get('F1@5', 0))
        )

    def aggregate(self, other: 'DetectionMetrics') -> 'DetectionMetrics':
        """Combine with another metric (weighted average)"""
        total = self.n_cases + other.n_cases
        return DetectionMetrics(
            precision=(self.precision * self.n_cases + other.precision * other.n_cases) / total,
            recall=(self.recall * self.n_cases + other.recall * other.n_cases) / total,
            f1=(self.f1 * self.n_cases + other.f1 * other.n_cases) / total,
            n_cases=total
        )


def load_problem_codes(path: str) -> Dict:
    """Load problem_codes.json taxonomy"""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_csv_results(path: str) -> Dict[str, Dict]:
    """Load detection results CSV into dict by case_id"""
    results = {}
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            case_id = row['case_id']
            results[case_id] = row
    return results


def extract_category_prefix(category: str) -> str:
    """Extract category prefix (e.g., '01: คู่สมรส...' -> '01')"""
    return category.split(':')[0].strip()


def group_codes_by_category(problem_codes: Dict) -> Dict[str, List[str]]:
    """Group problem codes by category prefix"""
    by_category = defaultdict(list)
    for code, data in problem_codes.items():
        category = data.get('category', '')
        prefix = extract_category_prefix(category)
        by_category[prefix].append(code)
    return dict(by_category)


def count_keywords_by_category(problem_codes: Dict) -> Dict[str, int]:
    """Count total keywords per category"""
    keyword_counts = defaultdict(int)
    for code, data in problem_codes.items():
        category = data.get('category', '')
        prefix = extract_category_prefix(category)
        keywords = data.get('keywords', [])
        keyword_counts[prefix] += len(keywords)
    return dict(keyword_counts)


def compute_category_metrics(
    results: Dict[str, Dict],
    problem_codes: Dict
) -> Dict[str, DetectionMetrics]:
    """Aggregate detection metrics by category from case results

    NOTE: This approximates category performance by looking at case-level metrics.
    Actual per-category ground truth matching would require detection_cache.json
    """
    by_category = defaultdict(list)

    # Map case_id patterns to categories (heuristic)
    case_category_map = {
        'CHILD': '02',
        'ELDER': '03',
        'DISABLED': 'พิการ',
        'HOMELESS': 'ปัญหาที่อยู่อาศัยและเศรษฐกิจ (ICD-10)',
        'MENTAL': 'สุขภาพจิต',
        'SUBSTANCE': 'สารเสพติด',
        'NCD': 'NCD',
        'HIV_TB': 'โรคติดต่อ',
        'BEDRIDDEN': 'ผู้สูงอายุ',
        'REHAB': 'ผู้สูงอายุ',
        'FINANCE': 'ปัญหาที่อยู่อาศัยและเศรษฐกิจ (ICD-10)',
        'LOVE': '01',
        'FAMILY': 'ปัญหาครอบครัว',
        'VIOLENCE': 'ความรุนแรง (ICD-10)',
        'ADV': 'ปัญหาอื่นๆ',
        'NEG': 'ปัญหาอื่นๆ'
    }

    for case_id, row in results.items():
        # Map case to category
        category = None
        for prefix, cat in case_category_map.items():
            if case_id.startswith(prefix):
                category = cat
                break

        if category:
            metrics = DetectionMetrics.from_csv_row(row)
            by_category[category].append(metrics)

    # Aggregate metrics per category
    aggregated = {}
    for category, metrics_list in by_category.items():
        combined = metrics_list[0]
        for m in metrics_list[1:]:
            combined = combined.aggregate(m)
        aggregated[category] = combined

    return aggregated


def build_detection_accuracy_table(
    baseline_results: Dict[str, Dict],
    l1l2_results: Dict[str, Dict],
    problem_codes: Dict,
    output_path: str
):
    """Generate detection_accuracy_v2.csv"""

    # Get category groups
    category_groups = group_codes_by_category(problem_codes)

    # Compute aggregate metrics
    baseline_by_cat = compute_category_metrics(baseline_results, problem_codes)
    l1l2_by_cat = compute_category_metrics(l1l2_results, problem_codes)

    # Build output rows
    rows = []

    for category in sorted(set(list(baseline_by_cat.keys()) + list(l1l2_by_cat.keys()))):
        baseline = baseline_by_cat.get(category, DetectionMetrics(0, 0, 0, 0))
        l1l2 = l1l2_by_cat.get(category, DetectionMetrics(0, 0, 0, 0))

        # Get category full name
        full_name = category
        for code, data in problem_codes.items():
            if extract_category_prefix(data['category']) == category:
                full_name = data['category']
                break

        rows.append({
            'category': category,
            'category_name': full_name,
            'n_codes': len(category_groups.get(category, [])),
            'baseline_precision': f"{baseline.precision:.4f}",
            'baseline_recall': f"{baseline.recall:.4f}",
            'baseline_f1': f"{baseline.f1:.4f}",
            'l1l2_precision': f"{l1l2.precision:.4f}",
            'l1l2_recall': f"{l1l2.recall:.4f}",
            'l1l2_f1': f"{l1l2.f1:.4f}",
            'precision_improvement': f"{(l1l2.precision - baseline.precision):.4f}",
            'recall_improvement': f"{(l1l2.recall - baseline.recall):.4f}",
            'f1_improvement': f"{(l1l2.f1 - baseline.f1):.4f}",
            'n_cases': max(baseline.n_cases, l1l2.n_cases)
        })

    # Write CSV
    fieldnames = [
        'category', 'category_name', 'n_codes',
        'baseline_precision', 'baseline_recall', 'baseline_f1',
        'l1l2_precision', 'l1l2_recall', 'l1l2_f1',
        'precision_improvement', 'recall_improvement', 'f1_improvement',
        'n_cases'
    ]

    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ Generated {output_path} ({len(rows)} categories)")


def build_keyword_reduction_table(
    problem_codes: Dict,
    output_path: str
):
    """Generate keyword_reduction_summary.csv

    Shows keyword count per category and identifies high-ambiguity keywords
    """

    # Count keywords by category
    keyword_counts = count_keywords_by_category(problem_codes)
    category_groups = group_codes_by_category(problem_codes)

    rows = []

    for category in sorted(keyword_counts.keys()):
        codes = category_groups.get(category, [])
        total_keywords = keyword_counts[category]
        avg_per_code = total_keywords / len(codes) if codes else 0

        # Get full category name
        full_name = category
        for code in codes:
            if code in problem_codes:
                full_name = problem_codes[code]['category']
                break

        # Count codes with context_validation
        codes_with_validation = sum(
            1 for code in codes
            if 'context_validation' in problem_codes.get(code, {})
        )

        rows.append({
            'category': category,
            'category_name': full_name,
            'n_codes': len(codes),
            'total_keywords': total_keywords,
            'avg_keywords_per_code': f"{avg_per_code:.1f}",
            'codes_with_context_validation': codes_with_validation,
            'validation_ratio': f"{codes_with_validation / len(codes):.2f}" if codes else "0.00"
        })

    # Write CSV
    fieldnames = [
        'category', 'category_name', 'n_codes',
        'total_keywords', 'avg_keywords_per_code',
        'codes_with_context_validation', 'validation_ratio'
    ]

    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ Generated {output_path} ({len(rows)} categories)")


def build_examples_table(
    baseline_results: Dict[str, Dict],
    l1l2_results: Dict[str, Dict],
    output_path: str
):
    """Generate detection_examples_comparison.csv

    Select 6 representative test cases showing before/after improvement
    """

    # Calculate improvement for each case
    improvements = []

    for case_id in baseline_results.keys():
        if case_id not in l1l2_results:
            continue

        baseline = baseline_results[case_id]
        l1l2 = l1l2_results[case_id]

        baseline_f1 = float(baseline.get('F1@5', 0))
        l1l2_f1 = float(l1l2.get('F1@5', 0))
        improvement = l1l2_f1 - baseline_f1

        improvements.append({
            'case_id': case_id,
            'complexity': baseline.get('complexity', 'unknown'),
            'improvement': improvement,
            'baseline_f1': baseline_f1,
            'l1l2_f1': l1l2_f1
        })

    # Sort by improvement (descending) and select top 3 + bottom 3
    improvements.sort(key=lambda x: x['improvement'], reverse=True)

    # Select diverse examples: 2 high improvement, 2 medium, 2 low/negative
    n = len(improvements)
    selected_indices = [
        0,  # Best improvement
        n // 3,  # Upper-middle
        n // 2,  # Middle
        2 * n // 3,  # Lower-middle
        n - 2,  # Poor
        n - 1   # Worst
    ]

    selected = [improvements[i] for i in selected_indices if i < n]

    # Build output rows
    rows = []
    for item in selected[:6]:  # Ensure exactly 6
        case_id = item['case_id']
        baseline = baseline_results[case_id]
        l1l2 = l1l2_results[case_id]

        rows.append({
            'case_id': case_id,
            'complexity': item['complexity'],
            'baseline_precision': f"{float(baseline.get('P@5', 0)):.4f}",
            'baseline_recall': f"{float(baseline.get('R@5', 0)):.4f}",
            'baseline_f1': f"{item['baseline_f1']:.4f}",
            'l1l2_precision': f"{float(l1l2.get('P@5', 0)):.4f}",
            'l1l2_recall': f"{float(l1l2.get('R@5', 0)):.4f}",
            'l1l2_f1': f"{item['l1l2_f1']:.4f}",
            'f1_improvement': f"{item['improvement']:.4f}",
            'n_problems_detected': l1l2.get('n_problems', 'N/A')
        })

    # Write CSV
    fieldnames = [
        'case_id', 'complexity',
        'baseline_precision', 'baseline_recall', 'baseline_f1',
        'l1l2_precision', 'l1l2_recall', 'l1l2_f1',
        'f1_improvement', 'n_problems_detected'
    ]

    with open(output_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ Generated {output_path} ({len(rows)} examples)")


def main():
    parser = argparse.ArgumentParser(
        description='Build detection comparison tables for thesis'
    )
    parser.add_argument(
        '--format',
        default='csv',
        choices=['csv'],
        help='Output format (currently only CSV supported)'
    )
    parser.add_argument(
        '--output-dir',
        default='tables/',
        help='Output directory for generated tables'
    )
    parser.add_argument(
        '--problem-codes',
        default='data/problem_codes.json',
        help='Path to problem_codes.json'
    )
    parser.add_argument(
        '--baseline',
        default='ablation_results/baseline_results.csv',
        help='Path to baseline (L1-only) results CSV'
    )
    parser.add_argument(
        '--l1l2',
        default='ablation_results/rq1_results.csv',
        help='Path to L1+L2 results CSV'
    )

    args = parser.parse_args()

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 80)
    print("Building Detection Tables")
    print("=" * 80)
    print(f"Problem codes: {args.problem_codes}")
    print(f"Baseline: {args.baseline}")
    print(f"L1+L2: {args.l1l2}")
    print(f"Output: {output_dir}")
    print("=" * 80)

    # Load data
    print("\n📂 Loading data...")
    problem_codes = load_problem_codes(args.problem_codes)
    baseline_results = load_csv_results(args.baseline)
    l1l2_results = load_csv_results(args.l1l2)

    print(f"   {len(problem_codes)} problem codes")
    print(f"   {len(baseline_results)} baseline cases")
    print(f"   {len(l1l2_results)} L1+L2 cases")

    # Generate tables
    print("\n🔨 Generating tables...")

    build_detection_accuracy_table(
        baseline_results,
        l1l2_results,
        problem_codes,
        output_dir / 'detection_accuracy_v2.csv'
    )

    build_keyword_reduction_table(
        problem_codes,
        output_dir / 'keyword_reduction_summary.csv'
    )

    build_examples_table(
        baseline_results,
        l1l2_results,
        output_dir / 'detection_examples_comparison.csv'
    )

    print("\n" + "=" * 80)
    print("✅ All tables generated successfully")
    print("=" * 80)
    print(f"\nOutput files:")
    print(f"  • {output_dir / 'detection_accuracy_v2.csv'}")
    print(f"  • {output_dir / 'keyword_reduction_summary.csv'}")
    print(f"  • {output_dir / 'detection_examples_comparison.csv'}")


if __name__ == '__main__':
    main()
