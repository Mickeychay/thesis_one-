#!/usr/bin/env python3
"""
Generate detection improvement figures for thesis.
Creates 3 key figures comparing before/after taxonomy fix.
"""

import json
import matplotlib.pyplot as plt
import matplotlib
import numpy as np
from pathlib import Path

# Use non-interactive backend
matplotlib.use('Agg')

# Set Thai font if available
try:
    plt.rcParams['font.family'] = 'Tahoma'
except:
    pass

def load_data():
    """Load old cache, new cache, and ground truth."""

    # Load OLD cache (before fix)
    with open('evaluation_results/model_comparison/l2_model_comparison_typhoon8b_vs_gemma4b.json', 'r', encoding='utf-8') as f:
        old_cache = json.load(f)

    # Load NEW cache (after fix)
    with open('ablation_results/detection_cache_v2.json', 'r', encoding='utf-8') as f:
        new_cache = json.load(f)

    # Load ground truth
    with open('data/expanded_ground_truth.json', 'r', encoding='utf-8') as f:
        gt_data = json.load(f)

    # Extract ground truth codes
    gt_dict = {}
    for case in gt_data['cases']:
        case_id = case['case_id']
        expected = case.get('expected_diagnosis', {})
        problem_list = expected.get('problem_list', [])
        codes = [p['code'] for p in problem_list if p.get('code_type') == 'SOCIAL']
        gt_dict[case_id] = codes

    return old_cache, new_cache, gt_dict


def calculate_category_metrics(cache_data, gt_dict, model_key):
    """Calculate precision/recall by category."""

    if model_key not in cache_data.get('per_case', {}):
        return {}

    cases = cache_data['per_case'][model_key]
    category_stats = {}

    for case in cases:
        case_id = case['case_id']
        detected = set([p['code'] for p in case.get('detected_problems', [])])
        expected = set(gt_dict.get(case_id, []))

        # Track by category (only 2-digit social codes)
        for code in detected:
            if not code or len(code) < 2:
                continue
            cat = code[:2]
            if not cat.isdigit():
                continue

            if cat not in category_stats:
                category_stats[cat] = {'tp': 0, 'fp': 0, 'fn': 0}

            if code in expected:
                category_stats[cat]['tp'] += 1
            else:
                category_stats[cat]['fp'] += 1

        for code in expected - detected:
            if not code or len(code) < 2:
                continue
            cat = code[:2]
            if not cat.isdigit():
                continue

            if cat not in category_stats:
                category_stats[cat] = {'tp': 0, 'fp': 0, 'fn': 0}
            category_stats[cat]['fn'] += 1

    # Calculate metrics
    metrics = {}
    for cat, stats in category_stats.items():
        precision = stats['tp'] / (stats['tp'] + stats['fp']) if (stats['tp'] + stats['fp']) > 0 else 0
        recall = stats['tp'] / (stats['tp'] + stats['fn']) if (stats['tp'] + stats['fn']) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        metrics[cat] = {
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'tp': stats['tp'],
            'fp': stats['fp'],
            'fn': stats['fn']
        }

    return metrics


def figure1_precision_by_category(old_metrics, new_metrics, output_dir):
    """Figure 1: Detection Precision by Category (Before vs After)."""

    # Select top categories by total detections
    categories = sorted(
        set(old_metrics.keys()) | set(new_metrics.keys()),
        key=lambda c: old_metrics.get(c, {}).get('tp', 0) + old_metrics.get(c, {}).get('fp', 0) +
                      new_metrics.get(c, {}).get('tp', 0) + new_metrics.get(c, {}).get('fp', 0),
        reverse=True
    )[:10]

    old_precision = [old_metrics.get(c, {}).get('precision', 0) * 100 for c in categories]
    new_precision = [new_metrics.get(c, {}).get('precision', 0) * 100 for c in categories]

    x = np.arange(len(categories))
    width = 0.35

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.bar(x - width/2, old_precision, width, label='Before Fix', color='#F87171', alpha=0.9)
    ax.bar(x + width/2, new_precision, width, label='After Fix', color='#22D3EE', alpha=0.9)

    ax.set_xlabel('Problem Category', fontsize=12, fontweight='bold')
    ax.set_ylabel('Precision (%)', fontsize=12, fontweight='bold')
    ax.set_title('Detection Precision by Category\n(Before vs After Taxonomy Fix)',
                 fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels([f'{c}XX' for c in categories], rotation=0)
    ax.legend(fontsize=11)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_ylim(0, 100)

    # Add value labels on bars
    for i, (old_val, new_val) in enumerate(zip(old_precision, new_precision)):
        if old_val > 3:
            ax.text(i - width/2, old_val + 2, f'{old_val:.0f}%', ha='center', va='bottom', fontsize=9)
        if new_val > 3:
            ax.text(i + width/2, new_val + 2, f'{new_val:.0f}%', ha='center', va='bottom', fontsize=9)

    plt.tight_layout()
    plt.savefig(output_dir / 'detection_precision_by_category.png', dpi=300, bbox_inches='tight')
    print(f'✅ Created: detection_precision_by_category.png')
    plt.close()


def figure2_false_positive_reduction(old_metrics, new_metrics, output_dir):
    """Figure 2: False Positive Reduction by Category."""

    # Calculate FP reduction for top categories
    fp_data = []
    for cat in sorted(old_metrics.keys()):
        old_fp = old_metrics.get(cat, {}).get('fp', 0)
        new_fp = new_metrics.get(cat, {}).get('fp', 0)
        if old_fp > 0:  # Only categories that had FP
            fp_data.append((cat, old_fp, new_fp, old_fp - new_fp))

    # Sort by reduction amount and take top 10
    fp_data.sort(key=lambda x: x[3], reverse=True)
    fp_data = fp_data[:10]

    if not fp_data:
        print('⚠️ No FP reduction data available')
        return

    categories = [f'{d[0]}XX' for d in fp_data]
    old_fp = [d[1] for d in fp_data]
    new_fp = [d[2] for d in fp_data]
    reduction = [d[3] for d in fp_data]

    y_pos = np.arange(len(categories))

    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(y_pos - 0.2, old_fp, 0.4, label='Before Fix', color='#F87171', alpha=0.9)
    ax.barh(y_pos + 0.2, new_fp, 0.4, label='After Fix', color='#22D3EE', alpha=0.9)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(categories)
    ax.set_xlabel('False Positive Count (out of 101 test cases)', fontsize=12, fontweight='bold')
    ax.set_title('False Positive Reduction by Category', fontsize=14, fontweight='bold', pad=20)
    ax.legend(fontsize=11)
    ax.grid(axis='x', alpha=0.3, linestyle='--')

    # Add reduction labels
    for i, (old_val, new_val, red) in enumerate(zip(old_fp, new_fp, reduction)):
        ax.text(max(old_val, new_val) + 2, i, f'-{red}',
                ha='left', va='center', fontsize=9, color='#16A34A', fontweight='bold')

    plt.tight_layout()
    plt.savefig(output_dir / 'false_positive_reduction.png', dpi=300, bbox_inches='tight')
    print(f'✅ Created: false_positive_reduction.png')
    plt.close()


def figure3_overall_metrics_comparison(old_cache, new_cache, gt_dict, output_dir):
    """Figure 3: Overall Metrics Comparison (Bar chart)."""

    model_key = 'h2l/typhoon2-8b-instruct:latest'

    def calc_overall(cache):
        if model_key not in cache.get('per_case', {}):
            return None

        cases = cache['per_case'][model_key]
        tp, fp, fn = 0, 0, 0

        for case in cases:
            case_id = case['case_id']
            detected = set([p['code'] for p in case.get('detected_problems', [])])
            expected = set(gt_dict.get(case_id, []))

            tp += len(detected & expected)
            fp += len(detected - expected)
            fn += len(expected - detected)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

        return {'precision': precision * 100, 'recall': recall * 100, 'f1': f1 * 100, 'fp': fp}

    old_overall = calc_overall(old_cache)
    new_overall = calc_overall(new_cache)

    if not old_overall or not new_overall:
        print('⚠️ Cannot calculate overall metrics')
        return

    metrics = ['Precision', 'Recall', 'F1 Score']
    old_values = [old_overall['precision'], old_overall['recall'], old_overall['f1']]
    new_values = [new_overall['precision'], new_overall['recall'], new_overall['f1']]

    x = np.arange(len(metrics))
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, 6))
    bars1 = ax.bar(x - width/2, old_values, width, label='Before Fix (Aug 31)', color='#F87171', alpha=0.9)
    bars2 = ax.bar(x + width/2, new_values, width, label='After Fix (Oct 7)', color='#22D3EE', alpha=0.9)

    ax.set_ylabel('Score (%)', fontsize=12, fontweight='bold')
    ax.set_title('Overall Detection Performance\n(Taxonomy Fix Impact)', fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=11)
    ax.legend(fontsize=11)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_ylim(0, 100)

    # Add value labels
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + 2,
                    f'{height:.1f}%',
                    ha='center', va='bottom', fontsize=10, fontweight='bold')

    # Add improvement arrows
    for i, (old_val, new_val) in enumerate(zip(old_values, new_values)):
        improvement = new_val - old_val
        color = '#16A34A' if improvement > 0 else '#DC2626'
        ax.annotate('', xy=(i + width/2, new_val), xytext=(i - width/2, old_val),
                    arrowprops=dict(arrowstyle='->', lw=1.5, color=color, alpha=0.6))

    # Add FP reduction note
    fp_reduction = ((old_overall['fp'] - new_overall['fp']) / old_overall['fp'] * 100)
    ax.text(0.98, 0.02, f'False Positives: {old_overall["fp"]:.0f} → {new_overall["fp"]:.0f} ({fp_reduction:.0f}% reduction)',
            transform=ax.transAxes, ha='right', va='bottom',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
            fontsize=10, fontweight='bold')

    plt.tight_layout()
    plt.savefig(output_dir / 'overall_metrics_comparison.png', dpi=300, bbox_inches='tight')
    print(f'✅ Created: overall_metrics_comparison.png')
    plt.close()


def main():
    """Generate all detection figures."""

    print('🎨 Generating detection improvement figures...')
    print()

    # Create output directory
    output_dir = Path('output/figures')
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load data
    print('📊 Loading data...')
    old_cache, new_cache, gt_dict = load_data()

    model_key = 'h2l/typhoon2-8b-instruct:latest'

    # Calculate metrics
    print('📈 Calculating metrics...')
    old_metrics = calculate_category_metrics(old_cache, gt_dict, model_key)
    new_metrics = calculate_category_metrics(new_cache, gt_dict, model_key)

    print(f'   Found {len(old_metrics)} categories in old cache')
    print(f'   Found {len(new_metrics)} categories in new cache')
    print()

    # Generate figures
    print('🎨 Generating figures...')
    figure1_precision_by_category(old_metrics, new_metrics, output_dir)
    figure2_false_positive_reduction(old_metrics, new_metrics, output_dir)
    figure3_overall_metrics_comparison(old_cache, new_cache, gt_dict, output_dir)

    print()
    print('✅ All figures generated successfully!')
    print(f'📁 Output directory: {output_dir}')


if __name__ == '__main__':
    main()
