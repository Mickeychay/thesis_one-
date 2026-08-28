#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate IEEE Publication-Ready Results
========================================
Create comprehensive analysis and visualizations for IEEE paper
"""

import json
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
import seaborn as sns

# Set publication-quality plotting style
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['font.size'] = 10
plt.rcParams['font.family'] = 'serif'
plt.rcParams['axes.labelsize'] = 10
plt.rcParams['axes.titlesize'] = 11
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9
plt.rcParams['figure.titlesize'] = 12

# Use professional color palette
sns.set_palette("colorblind")


def load_all_results():
    """Load all analysis results"""
    print("📂 Loading analysis results...")

    with open('output/evaluation_results.json', 'r', encoding='utf-8') as f:
        eval_results = json.load(f)

    with open('output/statistical_tests.json', 'r', encoding='utf-8') as f:
        stats_results = json.load(f)

    with open('output/qualitative_case_studies.json', 'r', encoding='utf-8') as f:
        case_studies = json.load(f)

    return eval_results, stats_results, case_studies


def create_performance_comparison_table(eval_results: Dict) -> pd.DataFrame:
    """Create Table I: Performance Comparison (L1 vs L1+L2)"""

    l1_metrics = eval_results['l1_metrics']['overall']
    l2_metrics = eval_results['l1l2_metrics']['overall']

    data = {
        'Metric': ['Precision', 'Recall', 'F1-Score'],
        'L1 Only': [
            l1_metrics['precision'],
            l1_metrics['recall'],
            l1_metrics['f1']
        ],
        'L1+L2': [
            l2_metrics['precision'],
            l2_metrics['recall'],
            l2_metrics['f1']
        ],
        'Improvement (%)': [
            ((l2_metrics['precision'] - l1_metrics['precision']) / l1_metrics['precision'] * 100) if l1_metrics['precision'] > 0 else 0,
            ((l2_metrics['recall'] - l1_metrics['recall']) / l1_metrics['recall'] * 100) if l1_metrics['recall'] > 0 else 0,
            ((l2_metrics['f1'] - l1_metrics['f1']) / l1_metrics['f1'] * 100) if l1_metrics['f1'] > 0 else 0
        ]
    }

    df = pd.DataFrame(data)
    return df


def create_figure1_performance_comparison(eval_results: Dict):
    """Figure 1: Performance Metrics Comparison Bar Chart"""

    l1_metrics = eval_results['l1_metrics']['overall']
    l2_metrics = eval_results['l1l2_metrics']['overall']

    metrics = ['Precision', 'Recall', 'F1-Score']
    l1_values = [l1_metrics['precision'], l1_metrics['recall'], l1_metrics['f1']]
    l2_values = [l2_metrics['precision'], l2_metrics['recall'], l2_metrics['f1']]

    x = np.arange(len(metrics))
    width = 0.35

    fig, ax = plt.subplots(figsize=(7, 4))
    bars1 = ax.bar(x - width/2, l1_values, width, label='L1 Only', alpha=0.8)
    bars2 = ax.bar(x + width/2, l2_values, width, label='L1+L2', alpha=0.8)

    ax.set_ylabel('Score')
    ax.set_title('Performance Comparison: L1 vs L1+L2 Pipeline')
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.legend()
    ax.set_ylim(0, 1.0)
    ax.grid(axis='y', alpha=0.3)

    # Add value labels on bars
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.3f}',
                   ha='center', va='bottom', fontsize=8)

    plt.tight_layout()
    plt.savefig('output/figures/figure1_performance_comparison.png', dpi=300, bbox_inches='tight')
    plt.savefig('output/figures/figure1_performance_comparison.pdf', bbox_inches='tight')
    plt.close()
    print("✅ Figure 1 saved")


def create_figure2_confusion_matrices(eval_results: Dict):
    """Figure 2: Confusion Matrices for L1 and L1+L2"""

    # Calculate confusion matrix values from metrics
    l1 = eval_results['l1_metrics']['overall']
    l2 = eval_results['l1l2_metrics']['overall']

    # Get TP, FP, FN
    l1_tp = l1['tp']
    l1_fp = l1['fp']
    l1_fn = l1['fn']
    # TN = total negatives correctly identified (not directly available, set to 0 for problem detection)
    l1_tn = 0

    l2_tp = l2['tp']
    l2_fp = l2['fp']
    l2_fn = l2['fn']
    l2_tn = 0

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))

    for idx, (tp, fp, fn, tn, title) in enumerate([
        (l1_tp, l1_fp, l1_fn, l1_tn, 'L1 Only'),
        (l2_tp, l2_fp, l2_fn, l2_tn, 'L1+L2')
    ]):
        ax = axes[idx]

        # Create matrix
        matrix = np.array([
            [tn, fp],
            [fn, tp]
        ])

        im = ax.imshow(matrix, cmap='Blues', aspect='auto')

        # Labels
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(['Negative', 'Positive'])
        ax.set_yticklabels(['Negative', 'Positive'])
        ax.set_xlabel('Predicted')
        ax.set_ylabel('Actual')
        ax.set_title(f'{title} Confusion Matrix')

        # Add text annotations
        for i in range(2):
            for j in range(2):
                text_val = ax.text(j, i, matrix[i, j],
                              ha="center", va="center", color="black", fontsize=12)

        # Colorbar
        plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    plt.tight_layout()
    plt.savefig('output/figures/figure2_confusion_matrices.png', dpi=300, bbox_inches='tight')
    plt.savefig('output/figures/figure2_confusion_matrices.pdf', bbox_inches='tight')
    plt.close()
    print("✅ Figure 2 saved")


def create_figure3_precision_recall_distribution(eval_results: Dict):
    """Figure 3: Per-Case Precision and Recall Distribution"""

    l1_cases = eval_results['l1_metrics']['per_case']
    l2_cases = eval_results['l1l2_metrics']['per_case']

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))

    # Precision distribution
    ax = axes[0]
    l1_precision = [c['precision'] for c in l1_cases if c['precision'] is not None]
    l2_precision = [c['precision'] for c in l2_cases if c['precision'] is not None]

    ax.hist([l1_precision, l2_precision], bins=10, label=['L1 Only', 'L1+L2'], alpha=0.7)
    ax.set_xlabel('Precision')
    ax.set_ylabel('Number of Cases')
    ax.set_title('Precision Distribution Across Cases')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)

    # Recall distribution
    ax = axes[1]
    l1_recall = [c['recall'] for c in l1_cases if c['recall'] is not None]
    l2_recall = [c['recall'] for c in l2_cases if c['recall'] is not None]

    ax.hist([l1_recall, l2_recall], bins=10, label=['L1 Only', 'L1+L2'], alpha=0.7)
    ax.set_xlabel('Recall')
    ax.set_ylabel('Number of Cases')
    ax.set_title('Recall Distribution Across Cases')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig('output/figures/figure3_precision_recall_dist.png', dpi=300, bbox_inches='tight')
    plt.savefig('output/figures/figure3_precision_recall_dist.pdf', bbox_inches='tight')
    plt.close()
    print("✅ Figure 3 saved")


def create_figure4_l2_impact(eval_results: Dict):
    """Figure 4: L2 Validation Impact Analysis"""

    l1_cases = {c['case_id']: c for c in eval_results['l1_metrics']['per_case']}
    l2_cases = eval_results['l1l2_metrics']['per_case']

    improvements = []
    for case in l2_cases:
        case_id = case['case_id']
        if case_id in l1_cases:
            l1_f1 = l1_cases[case_id]['f1']
            l2_f1 = case['f1']
            if l1_f1 is not None and l2_f1 is not None:
                improvements.append(l2_f1 - l1_f1)

    fig, ax = plt.subplots(figsize=(8, 4))

    ax.hist(improvements, bins=20, edgecolor='black', alpha=0.7)
    ax.axvline(x=0, color='red', linestyle='--', linewidth=2, label='No Change')
    ax.axvline(x=np.mean(improvements), color='green', linestyle='--', linewidth=2,
               label=f'Mean: {np.mean(improvements):.3f}')

    ax.set_xlabel('F1-Score Change (L1+L2 - L1)')
    ax.set_ylabel('Number of Cases')
    ax.set_title('Impact of L2 Validation on F1-Score')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig('output/figures/figure4_l2_impact.png', dpi=300, bbox_inches='tight')
    plt.savefig('output/figures/figure4_l2_impact.pdf', bbox_inches='tight')
    plt.close()
    print("✅ Figure 4 saved")


def create_table2_statistical_tests(stats_results: Dict) -> pd.DataFrame:
    """Create Table II: Statistical Significance Tests"""

    tests = stats_results['statistical_tests']
    precision_test = tests['precision']
    recall_test = tests['recall']
    f1_test = tests['f1']

    data = {
        'Metric': ['Precision', 'Recall', 'F1-Score'],
        'Test': ['Wilcoxon Signed-Rank'] * 3,
        'Statistic': [
            precision_test['statistic'],
            recall_test['statistic'],
            f1_test['statistic']
        ],
        'p-value': [
            precision_test['p_value'],
            recall_test['p_value'],
            f1_test['p_value']
        ],
        'Significant (α=0.05)': [
            'Yes' if precision_test['is_significant'] else 'No',
            'Yes' if recall_test['is_significant'] else 'No',
            'Yes' if f1_test['is_significant'] else 'No'
        ]
    }

    df = pd.DataFrame(data)
    return df


def create_table3_case_study_summary(case_studies: Dict) -> pd.DataFrame:
    """Create Table III: Case Study Examples"""

    studies = case_studies['case_studies'][:5]  # Top 5 interesting cases

    data = {
        'Case ID': [s['case_id'] for s in studies],
        'Category': [s['category'] for s in studies],
        'Precision': [f"{s['metrics']['precision']:.3f}" for s in studies],
        'Recall': [f"{s['metrics']['recall']:.3f}" for s in studies],
        'F1': [f"{s['metrics']['f1']:.3f}" for s in studies],
        'TP/FP/FN': [f"{len(s['true_positives'])}/{len(s['false_positives'])}/{len(s['false_negatives'])}" for s in studies]
    }

    df = pd.DataFrame(data)
    return df


def generate_latex_tables(tables: Dict[str, pd.DataFrame]):
    """Generate LaTeX code for tables"""

    output_dir = Path('output/latex_tables')
    output_dir.mkdir(parents=True, exist_ok=True)

    for name, df in tables.items():
        latex_code = df.to_latex(index=False, float_format='%.3f', escape=False)

        # Save to file
        with open(output_dir / f'{name}.tex', 'w', encoding='utf-8') as f:
            f.write(latex_code)

        print(f"✅ LaTeX table saved: {name}.tex")


def create_results_summary_report(eval_results: Dict, stats_results: Dict, case_studies: Dict):
    """Create comprehensive results summary for IEEE paper"""

    report = []
    report.append("=" * 80)
    report.append("IEEE PUBLICATION-READY RESULTS SUMMARY")
    report.append("=" * 80)
    report.append("")

    # Overall Performance
    report.append("## I. OVERALL PERFORMANCE METRICS")
    report.append("")
    l1 = eval_results['l1_metrics']['overall']
    l2 = eval_results['l1l2_metrics']['overall']

    report.append(f"L1 Only Pipeline:")
    report.append(f"  - Precision: {l1['precision']:.4f}")
    report.append(f"  - Recall:    {l1['recall']:.4f}")
    report.append(f"  - F1-Score:  {l1['f1']:.4f}")
    report.append("")

    report.append(f"L1+L2 Pipeline:")
    report.append(f"  - Precision: {l2['precision']:.4f}")
    report.append(f"  - Recall:    {l2['recall']:.4f}")
    report.append(f"  - F1-Score:  {l2['f1']:.4f}")
    report.append("")

    # Improvements
    report.append("Improvements:")
    prec_imp = ((l2['precision'] - l1['precision']) / l1['precision'] * 100) if l1['precision'] > 0 else 0
    rec_imp = ((l2['recall'] - l1['recall']) / l1['recall'] * 100) if l1['recall'] > 0 else 0
    f1_imp = ((l2['f1'] - l1['f1']) / l1['f1'] * 100) if l1['f1'] > 0 else 0

    report.append(f"  - Precision: {prec_imp:+.2f}%")
    report.append(f"  - Recall:    {rec_imp:+.2f}%")
    report.append(f"  - F1-Score:  {f1_imp:+.2f}%")
    report.append("")

    # Statistical Significance
    report.append("## II. STATISTICAL SIGNIFICANCE")
    report.append("")

    # Access the nested structure correctly
    tests = stats_results['statistical_tests']
    for metric in ['precision', 'recall', 'f1']:
        test = tests[metric]
        report.append(f"{metric.capitalize()}:")
        report.append(f"  - Statistic: {test['statistic']:.4f}")
        report.append(f"  - p-value:   {test['p_value']:.6f}")
        report.append(f"  - Significant: {'Yes' if test['is_significant'] else 'No'} (α=0.05)")
        report.append("")

    # Case Studies
    report.append("## III. QUALITATIVE ANALYSIS")
    report.append("")
    report.append(f"Total cases analyzed: {len(case_studies['case_studies'])}")
    report.append("")
    report.append("Case categories:")
    for cat, count in case_studies['summary']['categories'].items():
        report.append(f"  - {cat}: {count} cases")
    report.append("")

    # Save report
    output_path = Path('output/ieee_results_summary.txt')
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report))

    print(f"✅ Results summary saved: {output_path}")

    # Print to console
    print('\n'.join(report))


def main():
    print("🔬 Generating IEEE Publication-Ready Results")
    print("=" * 80)
    print()

    # Create output directories
    Path('output/figures').mkdir(parents=True, exist_ok=True)
    Path('output/latex_tables').mkdir(parents=True, exist_ok=True)

    # Load all results
    eval_results, stats_results, case_studies = load_all_results()

    # Generate figures
    print("\n📊 Generating figures...")
    create_figure1_performance_comparison(eval_results)
    create_figure2_confusion_matrices(eval_results)
    create_figure3_precision_recall_distribution(eval_results)
    create_figure4_l2_impact(eval_results)

    # Generate tables
    print("\n📋 Generating tables...")
    tables = {
        'table1_performance_comparison': create_performance_comparison_table(eval_results),
        'table2_statistical_tests': create_table2_statistical_tests(stats_results),
        'table3_case_studies': create_table3_case_study_summary(case_studies)
    }

    # Save tables as CSV
    for name, df in tables.items():
        df.to_csv(f'output/{name}.csv', index=False)
        print(f"✅ CSV table saved: {name}.csv")

    # Generate LaTeX tables
    print("\n📝 Generating LaTeX tables...")
    generate_latex_tables(tables)

    # Create summary report
    print("\n📄 Generating results summary...")
    create_results_summary_report(eval_results, stats_results, case_studies)

    print("\n" + "=" * 80)
    print("✅ ALL IEEE PUBLICATION MATERIALS GENERATED")
    print("=" * 80)
    print("\nOutput files:")
    print("  📊 Figures: output/figures/")
    print("  📋 Tables (CSV): output/")
    print("  📝 LaTeX tables: output/latex_tables/")
    print("  📄 Summary: output/ieee_results_summary.txt")


if __name__ == "__main__":
    main()
