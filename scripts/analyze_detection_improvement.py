#!/usr/bin/env python3
"""
Detection Improvement Analysis

Compares two detection cache files (old vs new) and generates a detailed
before/after analysis report showing precision, recall, F1 improvements
and false positive reduction patterns.

Usage:
    python scripts/analyze_detection_improvement.py \
        --old analysis/detection_test_results.json \
        --new analysis/detection_test_results_final.json \
        --output analysis/detection_improvement_report.md
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple
from dataclasses import dataclass


@dataclass
class MetricsSummary:
    """Detection metrics for a single test run"""
    precision: float
    recall: float
    f1: float
    f2: float
    total_detected: int
    total_expected: int
    total_false_positives: int
    total_missing: int
    total_cases: int


def load_detection_results(path: str) -> Dict:
    """Load detection cache JSON file"""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_taxonomy(path: str = "data/problem_codes.json") -> Dict:
    """Load problem codes taxonomy"""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def calculate_f_score(precision: float, recall: float, beta: float = 1.0) -> float:
    """Calculate F-beta score"""
    if precision + recall == 0:
        return 0.0
    return (1 + beta**2) * (precision * recall) / (beta**2 * precision + recall)


def compute_metrics(results: Dict) -> MetricsSummary:
    """Compute aggregate metrics from test results"""
    test_cases = results.get('test_cases', [])
    
    if not test_cases:
        return MetricsSummary(0, 0, 0, 0, 0, 0, 0, 0, 0)
    
    total_detected = sum(len(tc.get('detected', [])) for tc in test_cases)
    total_expected = sum(len(tc.get('expected', [])) for tc in test_cases)
    total_fp = sum(len(tc.get('false_positives', [])) for tc in test_cases)
    total_missing = sum(len(tc.get('missing', [])) for tc in test_cases)
    
    # Micro-averaged metrics (aggregate TP, FP, FN first)
    precisions = [tc.get('precision', 0) for tc in test_cases]
    recalls = [tc.get('recall', 0) for tc in test_cases]
    
    avg_precision = sum(precisions) / len(test_cases)
    avg_recall = sum(recalls) / len(test_cases)
    
    f1 = calculate_f_score(avg_precision, avg_recall, beta=1.0)
    f2 = calculate_f_score(avg_precision, avg_recall, beta=2.0)
    
    return MetricsSummary(
        precision=avg_precision,
        recall=avg_recall,
        f1=f1,
        f2=f2,
        total_detected=total_detected,
        total_expected=total_expected,
        total_false_positives=total_fp,
        total_missing=total_missing,
        total_cases=len(test_cases)
    )


def analyze_false_positives(old_results: Dict, new_results: Dict, taxonomy: Dict) -> Dict:
    """Analyze false positive reduction patterns"""
    
    def get_fp_by_category(results: Dict) -> Dict[str, List[str]]:
        """Group false positives by category"""
        fp_by_cat = defaultdict(list)
        
        for tc in results.get('test_cases', []):
            for fp_code in tc.get('false_positives', []):
                if fp_code in taxonomy:
                    category = taxonomy[fp_code].get('category', 'Unknown')
                    fp_by_cat[category].append({
                        'code': fp_code,
                        'name': taxonomy[fp_code].get('name', fp_code),
                        'case_id': tc.get('id', 'unknown'),
                        'text': tc.get('text', '')[:100]
                    })
        
        return fp_by_cat
    
    old_fp = get_fp_by_category(old_results)
    new_fp = get_fp_by_category(new_results)
    
    # Find categories with improved FP rates
    improved_categories = []
    for cat in set(list(old_fp.keys()) + list(new_fp.keys())):
        old_count = len(old_fp.get(cat, []))
        new_count = len(new_fp.get(cat, []))
        
        if old_count > new_count:
            reduction_pct = ((old_count - new_count) / old_count * 100) if old_count > 0 else 0
            improved_categories.append({
                'category': cat,
                'old_count': old_count,
                'new_count': new_count,
                'reduction': old_count - new_count,
                'reduction_pct': reduction_pct,
                'eliminated': old_fp.get(cat, [])[:3]  # Sample eliminated FPs
            })
    
    improved_categories.sort(key=lambda x: x['reduction'], reverse=True)
    
    return {
        'old_fp_by_category': dict(old_fp),
        'new_fp_by_category': dict(new_fp),
        'improved_categories': improved_categories,
        'total_old_fp': sum(len(v) for v in old_fp.values()),
        'total_new_fp': sum(len(v) for v in new_fp.values())
    }


def analyze_by_category(old_results: Dict, new_results: Dict, taxonomy: Dict) -> List[Dict]:
    """Compare detection accuracy by problem category"""
    
    def get_category_metrics(results: Dict) -> Dict[str, Dict]:
        """Compute per-category metrics"""
        cat_stats = defaultdict(lambda: {'tp': 0, 'fp': 0, 'fn': 0, 'expected': set(), 'detected': set()})
        
        for tc in results.get('test_cases', []):
            expected = set(tc.get('expected', []))
            detected = set(tc.get('detected', []))
            fp = set(tc.get('false_positives', []))
            missing = set(tc.get('missing', []))
            
            tp = expected & detected
            
            # Group by category
            for code in expected:
                if code in taxonomy:
                    cat = taxonomy[code].get('category', 'Unknown')
                    cat_stats[cat]['expected'].add(code)
            
            for code in detected:
                if code in taxonomy:
                    cat = taxonomy[code].get('category', 'Unknown')
                    cat_stats[cat]['detected'].add(code)
            
            for code in tp:
                if code in taxonomy:
                    cat = taxonomy[code].get('category', 'Unknown')
                    cat_stats[cat]['tp'] += 1
            
            for code in fp:
                if code in taxonomy:
                    cat = taxonomy[code].get('category', 'Unknown')
                    cat_stats[cat]['fp'] += 1
            
            for code in missing:
                if code in taxonomy:
                    cat = taxonomy[code].get('category', 'Unknown')
                    cat_stats[cat]['fn'] += 1
        
        # Calculate metrics
        cat_metrics = {}
        for cat, stats in cat_stats.items():
            tp = stats['tp']
            fp = stats['fp']
            fn = stats['fn']
            
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0
            f1 = calculate_f_score(precision, recall, 1.0)
            
            cat_metrics[cat] = {
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'tp': tp,
                'fp': fp,
                'fn': fn
            }
        
        return cat_metrics
    
    old_cat_metrics = get_category_metrics(old_results)
    new_cat_metrics = get_category_metrics(new_results)
    
    # Compare categories
    all_categories = set(list(old_cat_metrics.keys()) + list(new_cat_metrics.keys()))
    
    comparisons = []
    for cat in sorted(all_categories):
        old_m = old_cat_metrics.get(cat, {'precision': 0, 'recall': 0, 'f1': 0, 'tp': 0, 'fp': 0, 'fn': 0})
        new_m = new_cat_metrics.get(cat, {'precision': 0, 'recall': 0, 'f1': 0, 'tp': 0, 'fp': 0, 'fn': 0})
        
        comparisons.append({
            'category': cat,
            'old_precision': old_m['precision'],
            'new_precision': new_m['precision'],
            'precision_delta': new_m['precision'] - old_m['precision'],
            'old_recall': old_m['recall'],
            'new_recall': new_m['recall'],
            'recall_delta': new_m['recall'] - old_m['recall'],
            'old_f1': old_m['f1'],
            'new_f1': new_m['f1'],
            'f1_delta': new_m['f1'] - old_m['f1'],
            'old_fp': old_m['fp'],
            'new_fp': new_m['fp'],
            'fp_reduction': old_m['fp'] - new_m['fp']
        })
    
    # Sort by F1 improvement
    comparisons.sort(key=lambda x: x['f1_delta'], reverse=True)
    
    return comparisons


def generate_markdown_report(
    old_metrics: MetricsSummary,
    new_metrics: MetricsSummary,
    fp_analysis: Dict,
    category_comparison: List[Dict],
    old_path: str,
    new_path: str
) -> str:
    """Generate markdown report"""
    
    lines = [
        "# Detection Improvement Analysis Report",
        "",
        f"**Old Results:** `{old_path}`  ",
        f"**New Results:** `{new_path}`  ",
        f"**Generated:** {Path(__file__).name}",
        "",
        "---",
        "",
        "## Executive Summary",
        "",
        f"**Total Test Cases:** {old_metrics.total_cases} → {new_metrics.total_cases}",
        "",
        "### Overall Metrics Comparison",
        "",
        "| Metric | Old | New | Δ | Δ% |",
        "|--------|-----|-----|---|-----|",
    ]
    
    # Precision
    prec_delta = new_metrics.precision - old_metrics.precision
    prec_delta_pct = (prec_delta / old_metrics.precision * 100) if old_metrics.precision > 0 else 0
    lines.append(f"| **Precision** | {old_metrics.precision:.1%} | {new_metrics.precision:.1%} | "
                 f"{prec_delta:+.1%} | {prec_delta_pct:+.1f}% |")
    
    # Recall
    rec_delta = new_metrics.recall - old_metrics.recall
    rec_delta_pct = (rec_delta / old_metrics.recall * 100) if old_metrics.recall > 0 else 0
    lines.append(f"| **Recall** | {old_metrics.recall:.1%} | {new_metrics.recall:.1%} | "
                 f"{rec_delta:+.1%} | {rec_delta_pct:+.1f}% |")
    
    # F1
    f1_delta = new_metrics.f1 - old_metrics.f1
    f1_delta_pct = (f1_delta / old_metrics.f1 * 100) if old_metrics.f1 > 0 else 0
    lines.append(f"| **F1 Score** | {old_metrics.f1:.1%} | {new_metrics.f1:.1%} | "
                 f"{f1_delta:+.1%} | {f1_delta_pct:+.1f}% |")
    
    # F2
    f2_delta = new_metrics.f2 - old_metrics.f2
    f2_delta_pct = (f2_delta / old_metrics.f2 * 100) if old_metrics.f2 > 0 else 0
    lines.append(f"| **F2 Score** | {old_metrics.f2:.1%} | {new_metrics.f2:.1%} | "
                 f"{f2_delta:+.1%} | {f2_delta_pct:+.1f}% |")
    
    lines.extend([
        "",
        "### False Positive Reduction",
        "",
        f"| Metric | Old | New | Reduction | Reduction % |",
        f"|--------|-----|-----|-----------|-------------|",
    ])
    
    fp_old = old_metrics.total_false_positives
    fp_new = new_metrics.total_false_positives
    fp_reduction = fp_old - fp_new
    fp_reduction_pct = (fp_reduction / fp_old * 100) if fp_old > 0 else 0
    
    lines.append(f"| **Total False Positives** | {fp_old} | {fp_new} | "
                 f"{fp_reduction} | {fp_reduction_pct:.1f}% |")
    
    lines.extend([
        "",
        "---",
        "",
        "## Detailed Analysis",
        "",
        "### 1. False Positive Reduction by Category",
        "",
    ])
    
    if fp_analysis['improved_categories']:
        lines.append("Categories with reduced false positives:")
        lines.append("")
        
        for cat_info in fp_analysis['improved_categories'][:10]:
            lines.append(f"#### {cat_info['category']}")
            lines.append("")
            lines.append(f"- **Old FP Count:** {cat_info['old_count']}")
            lines.append(f"- **New FP Count:** {cat_info['new_count']}")
            lines.append(f"- **Reduction:** {cat_info['reduction']} ({cat_info['reduction_pct']:.1f}%)")
            
            if cat_info['eliminated']:
                lines.append("")
                lines.append("**Sample Eliminated False Positives:**")
                for fp in cat_info['eliminated']:
                    lines.append(f"- `{fp['code']}` {fp['name']} (Case: {fp['case_id']})")
            lines.append("")
    else:
        lines.append("_No categories showed false positive reduction._")
        lines.append("")
    
    lines.extend([
        "---",
        "",
        "### 2. Performance by Problem Category",
        "",
        "| Category | Precision | Recall | F1 | FP Reduction |",
        "|----------|-----------|--------|-----|--------------|",
    ])
    
    for cat in category_comparison[:15]:
        cat_name = cat['category'][:50]
        prec_change = "✓" if cat['precision_delta'] > 0 else ("✗" if cat['precision_delta'] < 0 else "−")
        rec_change = "✓" if cat['recall_delta'] > 0 else ("✗" if cat['recall_delta'] < 0 else "−")
        f1_change = "✓" if cat['f1_delta'] > 0 else ("✗" if cat['f1_delta'] < 0 else "−")
        
        lines.append(
            f"| {cat_name} | "
            f"{cat['old_precision']:.0%}→{cat['new_precision']:.0%} {prec_change} | "
            f"{cat['old_recall']:.0%}→{cat['new_recall']:.0%} {rec_change} | "
            f"{cat['old_f1']:.0%}→{cat['new_f1']:.0%} {f1_change} | "
            f"{cat['old_fp']}→{cat['new_fp']} ({cat['fp_reduction']:+d}) |"
        )
    
    lines.extend([
        "",
        "---",
        "",
        "### 3. Key Improvements",
        "",
    ])
    
    # Identify top improvements
    top_precision = [c for c in category_comparison if c['precision_delta'] > 0][:3]
    top_recall = [c for c in category_comparison if c['recall_delta'] > 0][:3]
    top_f1 = [c for c in category_comparison if c['f1_delta'] > 0][:3]
    
    if top_precision:
        lines.append("**Top Precision Gains:**")
        for cat in top_precision:
            lines.append(f"- {cat['category']}: {cat['precision_delta']:+.1%}")
        lines.append("")
    
    if top_recall:
        lines.append("**Top Recall Gains:**")
        for cat in top_recall:
            lines.append(f"- {cat['category']}: {cat['recall_delta']:+.1%}")
        lines.append("")
    
    if top_f1:
        lines.append("**Top F1 Score Gains:**")
        for cat in top_f1:
            lines.append(f"- {cat['category']}: {cat['f1_delta']:+.1%}")
        lines.append("")
    
    lines.extend([
        "---",
        "",
        "## Conclusion",
        "",
    ])
    
    if prec_delta > 0 and fp_reduction > 0:
        lines.append(f"The new detector version shows **significant improvement** with precision "
                     f"increasing by {prec_delta_pct:.1f}% and false positives reduced by "
                     f"{fp_reduction_pct:.1f}%. ")
    elif prec_delta > 0:
        lines.append(f"The new detector version shows **improved precision** ({prec_delta_pct:+.1f}%). ")
    else:
        lines.append(f"The new detector version shows **mixed results**. ")
    
    if rec_delta > 0:
        lines.append(f"Recall also improved by {rec_delta_pct:+.1f}%, indicating better coverage.")
    elif rec_delta < -0.05:
        lines.append(f"Note: Recall decreased by {abs(rec_delta_pct):.1f}%, which may indicate "
                     f"more conservative detection.")
    
    lines.append("")
    lines.append(f"Overall F1 score: **{old_metrics.f1:.1%} → {new_metrics.f1:.1%}** "
                 f"({f1_delta_pct:+.1f}%)")
    
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Analyze detection improvement between two test runs"
    )
    parser.add_argument('--old', required=True, help='Path to old detection results JSON')
    parser.add_argument('--new', required=True, help='Path to new detection results JSON')
    parser.add_argument('--output', required=True, help='Output markdown report path')
    parser.add_argument('--taxonomy', default='data/problem_codes.json', 
                        help='Path to problem codes taxonomy')
    
    args = parser.parse_args()
    
    # Validate inputs
    if not Path(args.old).exists():
        print(f"Error: Old results file not found: {args.old}", file=sys.stderr)
        sys.exit(1)
    
    if not Path(args.new).exists():
        print(f"Error: New results file not found: {args.new}", file=sys.stderr)
        sys.exit(1)
    
    if not Path(args.taxonomy).exists():
        print(f"Error: Taxonomy file not found: {args.taxonomy}", file=sys.stderr)
        sys.exit(1)
    
    print(f"Loading detection results...")
    print(f"  Old: {args.old}")
    print(f"  New: {args.new}")
    print(f"  Taxonomy: {args.taxonomy}")
    print()
    
    # Load data
    old_results = load_detection_results(args.old)
    new_results = load_detection_results(args.new)
    taxonomy = load_taxonomy(args.taxonomy)
    
    print(f"Computing metrics...")
    old_metrics = compute_metrics(old_results)
    new_metrics = compute_metrics(new_results)
    
    print(f"Analyzing false positives...")
    fp_analysis = analyze_false_positives(old_results, new_results, taxonomy)
    
    print(f"Comparing categories...")
    category_comparison = analyze_by_category(old_results, new_results, taxonomy)
    
    print(f"Generating report...")
    report = generate_markdown_report(
        old_metrics,
        new_metrics,
        fp_analysis,
        category_comparison,
        args.old,
        args.new
    )
    
    # Write output
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print()
    print(f"✅ Report generated: {args.output}")
    print()
    print("Summary:")
    print(f"  Precision: {old_metrics.precision:.1%} → {new_metrics.precision:.1%} "
          f"({new_metrics.precision - old_metrics.precision:+.1%})")
    print(f"  Recall:    {old_metrics.recall:.1%} → {new_metrics.recall:.1%} "
          f"({new_metrics.recall - old_metrics.recall:+.1%})")
    print(f"  F1:        {old_metrics.f1:.1%} → {new_metrics.f1:.1%} "
          f"({new_metrics.f1 - old_metrics.f1:+.1%})")
    print(f"  False Positives: {old_metrics.total_false_positives} → {new_metrics.total_false_positives} "
          f"({old_metrics.total_false_positives - new_metrics.total_false_positives:+d}, "
          f"{(old_metrics.total_false_positives - new_metrics.total_false_positives) / old_metrics.total_false_positives * 100:.1f}% reduction)")
    print()


if __name__ == '__main__':
    main()
