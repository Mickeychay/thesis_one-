#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build Detection Figures for L2 Reliability Analysis
===================================================

Generate 3 key figures comparing before/after problem detection accuracy:
1. Detection Precision by Category (bar chart)
2. False Positive Reduction (horizontal bar)
3. Category Confusion Matrix (heatmap)

Usage:
    python build_detection_figures.py \
        --cache-v1 analysis/detection_cache_v1.json \
        --cache-v2 analysis/detection_cache_v2.json \
        --output-dir figures/detection/

Author: Generated for thesis Phase 1-2
"""

import json
import argparse
import logging
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import Rectangle

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Color scheme
COLOR_BEFORE = '#F87171'  # Red for v1/before
COLOR_AFTER = '#22D3EE'   # Cyan for v2/after
COLOR_NEUTRAL = '#94A3B8'  # Slate gray

# Target categories (ICPC-2 Social)
TARGET_CATEGORIES = ['01', '02', '06', '07', '08', '11', '14', '16', '17']

CATEGORY_NAMES = {
    '01': 'คู่สมรส',
    '02': 'พฤติกรรม',
    '06': 'อาหาร',
    '07': 'ทอดทิ้ง',
    '08': 'ครอบครัว',
    '11': 'การศึกษา',
    '14': 'ที่อยู่อาศัย',
    '16': 'สารเสพติด',
    '17': 'เพศ/ครรภ์'
}


def load_cache(cache_path: str) -> Dict:
    """Load detection cache JSON"""
    with open(cache_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    logger.info(f"Loaded cache: {cache_path}")
    return data


def extract_category(code: str) -> str:
    """Extract category prefix from code (e.g., '0101' -> '01')"""
    if not code or len(code) < 2:
        return 'XX'
    return code[:2]


def compute_precision_by_category(cache: Dict) -> Dict[str, float]:
    """
    Compute detection precision for each category.
    
    Precision = TP / (TP + FP)
    """
    category_stats = defaultdict(lambda: {'tp': 0, 'fp': 0})
    
    test_cases = cache.get('test_cases', [])
    
    for case in test_cases:
        expected = set(case.get('expected', []))
        detected = set(case.get('detected', []))
        
        # True positives
        tp_codes = expected & detected
        for code in tp_codes:
            cat = extract_category(code)
            category_stats[cat]['tp'] += 1
        
        # False positives
        fp_codes = detected - expected
        for code in fp_codes:
            cat = extract_category(code)
            category_stats[cat]['fp'] += 1
    
    # Compute precision
    precision = {}
    for cat, stats in category_stats.items():
        tp = stats['tp']
        fp = stats['fp']
        if tp + fp > 0:
            precision[cat] = tp / (tp + fp)
        else:
            precision[cat] = 0.0
    
    return precision


def identify_false_positive_patterns(cache: Dict, top_n: int = 5) -> List[Tuple[str, int, int]]:
    """
    Identify top false positive patterns.
    
    Returns: [(code, count_v1, count_v2), ...]
    """
    fp_counts = defaultdict(int)
    
    test_cases = cache.get('test_cases', [])
    
    for case in test_cases:
        expected = set(case.get('expected', []))
        detected = set(case.get('detected', []))
        fp_codes = detected - expected
        
        for code in fp_codes:
            fp_counts[code] += 1
    
    # Sort by count
    sorted_fps = sorted(fp_counts.items(), key=lambda x: x[1], reverse=True)
    
    return sorted_fps[:top_n]


def build_confusion_matrix(cache: Dict, categories: List[str]) -> np.ndarray:
    """
    Build category confusion matrix.
    
    Matrix[i,j] = number of times category i was predicted when category j was expected
    """
    n = len(categories)
    cat_to_idx = {cat: i for i, cat in enumerate(categories)}
    matrix = np.zeros((n, n))
    
    test_cases = cache.get('test_cases', [])
    
    for case in test_cases:
        expected = set(case.get('expected', []))
        detected = set(case.get('detected', []))
        
        expected_cats = {extract_category(code) for code in expected if extract_category(code) in cat_to_idx}
        detected_cats = {extract_category(code) for code in detected if extract_category(code) in cat_to_idx}
        
        # For each expected category, count what was detected
        for exp_cat in expected_cats:
            for det_cat in detected_cats:
                i = cat_to_idx[det_cat]
                j = cat_to_idx[exp_cat]
                matrix[i, j] += 1
    
    return matrix


def plot_precision_by_category(
    precision_v1: Dict[str, float],
    precision_v2: Dict[str, float],
    output_path: Path
):
    """
    Figure 1: Detection Precision by Category (bar chart)
    """
    categories = TARGET_CATEGORIES
    cat_labels = [CATEGORY_NAMES.get(cat, cat) for cat in categories]
    
    v1_values = [precision_v1.get(cat, 0.0) for cat in categories]
    v2_values = [precision_v2.get(cat, 0.0) for cat in categories]
    
    x = np.arange(len(categories))
    width = 0.35
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    bars1 = ax.bar(x - width/2, v1_values, width, label='Before', color=COLOR_BEFORE, alpha=0.9)
    bars2 = ax.bar(x + width/2, v2_values, width, label='After', color=COLOR_AFTER, alpha=0.9)
    
    ax.set_xlabel('Category', fontsize=12, fontweight='bold')
    ax.set_ylabel('Precision', fontsize=12, fontweight='bold')
    ax.set_title('Detection Precision by Category: Before vs After', fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(cat_labels, rotation=45, ha='right')
    ax.set_ylim(0, 1.0)
    ax.legend(loc='upper right', frameon=True, shadow=True)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.axhline(y=0.8, color='gray', linestyle=':', alpha=0.5, linewidth=1)
    
    # Add value labels on bars
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            if height > 0.05:
                ax.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                       f'{height:.2f}',
                       ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"✅ Saved: {output_path}")
    plt.close()


def plot_fp_reduction(
    fps_v1: List[Tuple[str, int]],
    fps_v2: List[Tuple[str, int]],
    output_path: Path
):
    """
    Figure 2: False Positive Reduction (horizontal bar)
    """
    # Merge and get top 5 from v1
    fp_dict_v1 = dict(fps_v1)
    fp_dict_v2 = dict(fps_v2)
    
    top_codes = [code for code, _ in fps_v1[:5]]
    
    v1_counts = [fp_dict_v1.get(code, 0) for code in top_codes]
    v2_counts = [fp_dict_v2.get(code, 0) for code in top_codes]
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    y = np.arange(len(top_codes))
    height = 0.35
    
    bars1 = ax.barh(y + height/2, v1_counts, height, label='Before', color=COLOR_BEFORE, alpha=0.9)
    bars2 = ax.barh(y - height/2, v2_counts, height, label='After', color=COLOR_AFTER, alpha=0.9)
    
    ax.set_xlabel('False Positive Count', fontsize=12, fontweight='bold')
    ax.set_ylabel('Problem Code', fontsize=12, fontweight='bold')
    ax.set_title('Top 5 False Positive Patterns: Reduction Analysis', fontsize=14, fontweight='bold', pad=20)
    ax.set_yticks(y)
    ax.set_yticklabels(top_codes)
    ax.legend(loc='lower right', frameon=True, shadow=True)
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    
    # Add value labels
    for bars in [bars1, bars2]:
        for bar in bars:
            width = bar.get_width()
            if width > 0:
                ax.text(width + 0.5, bar.get_y() + bar.get_height()/2.,
                       f'{int(width)}',
                       ha='left', va='center', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"✅ Saved: {output_path}")
    plt.close()


def plot_confusion_matrix(
    matrix_v1: np.ndarray,
    matrix_v2: np.ndarray,
    categories: List[str],
    output_path: Path
):
    """
    Figure 3: Category Confusion Matrix (heatmap) - Before vs After
    """
    cat_labels = [CATEGORY_NAMES.get(cat, cat) for cat in categories]
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))
    
    # Before
    sns.heatmap(matrix_v1, annot=True, fmt='.0f', cmap='Reds', 
                xticklabels=cat_labels, yticklabels=cat_labels,
                cbar_kws={'label': 'Count'}, ax=ax1, vmin=0)
    ax1.set_title('Before: Category Confusion', fontsize=13, fontweight='bold', pad=15)
    ax1.set_xlabel('Expected Category', fontsize=11, fontweight='bold')
    ax1.set_ylabel('Detected Category', fontsize=11, fontweight='bold')
    ax1.tick_params(axis='x', rotation=45)
    ax1.tick_params(axis='y', rotation=0)
    
    # After
    sns.heatmap(matrix_v2, annot=True, fmt='.0f', cmap='Blues',
                xticklabels=cat_labels, yticklabels=cat_labels,
                cbar_kws={'label': 'Count'}, ax=ax2, vmin=0)
    ax2.set_title('After: Category Confusion', fontsize=13, fontweight='bold', pad=15)
    ax2.set_xlabel('Expected Category', fontsize=11, fontweight='bold')
    ax2.set_ylabel('Detected Category', fontsize=11, fontweight='bold')
    ax2.tick_params(axis='x', rotation=45)
    ax2.tick_params(axis='y', rotation=0)
    
    plt.suptitle('Category Confusion Matrix: Before vs After', fontsize=15, fontweight='bold', y=0.98)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"✅ Saved: {output_path}")
    plt.close()


def main():
    parser = argparse.ArgumentParser(description='Build detection figures for L2 reliability analysis')
    parser.add_argument('--cache-v1', required=True, help='Path to v1 detection cache (before)')
    parser.add_argument('--cache-v2', required=True, help='Path to v2 detection cache (after)')
    parser.add_argument('--output-dir', default='figures/detection', help='Output directory for figures')
    
    args = parser.parse_args()
    
    logger.info("=" * 80)
    logger.info("Building Detection Figures")
    logger.info("=" * 80)
    logger.info(f"Cache V1 (before): {args.cache_v1}")
    logger.info(f"Cache V2 (after):  {args.cache_v2}")
    logger.info(f"Output dir: {args.output_dir}")
    logger.info("=" * 80)
    
    # Load caches
    cache_v1 = load_cache(args.cache_v1)
    cache_v2 = load_cache(args.cache_v2)
    
    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. Compute precision by category
    logger.info("Computing precision by category...")
    precision_v1 = compute_precision_by_category(cache_v1)
    precision_v2 = compute_precision_by_category(cache_v2)
    
    plot_precision_by_category(
        precision_v1,
        precision_v2,
        output_dir / 'detection_precision_by_category.png'
    )
    
    # 2. Identify false positive patterns
    logger.info("Identifying false positive patterns...")
    fps_v1 = identify_false_positive_patterns(cache_v1, top_n=5)
    fps_v2 = identify_false_positive_patterns(cache_v2, top_n=5)
    
    plot_fp_reduction(
        fps_v1,
        fps_v2,
        output_dir / 'false_positive_reduction.png'
    )
    
    # 3. Build confusion matrices
    logger.info("Building confusion matrices...")
    matrix_v1 = build_confusion_matrix(cache_v1, TARGET_CATEGORIES)
    matrix_v2 = build_confusion_matrix(cache_v2, TARGET_CATEGORIES)
    
    plot_confusion_matrix(
        matrix_v1,
        matrix_v2,
        TARGET_CATEGORIES,
        output_dir / 'category_confusion_matrix.png'
    )
    
    logger.info("=" * 80)
    logger.info("✅ All figures generated successfully")
    logger.info(f"   Output directory: {output_dir}")
    logger.info("=" * 80)
    
    # Print summary statistics
    logger.info("\nSummary Statistics:")
    logger.info("-" * 40)
    
    avg_precision_v1 = np.mean([precision_v1.get(cat, 0.0) for cat in TARGET_CATEGORIES])
    avg_precision_v2 = np.mean([precision_v2.get(cat, 0.0) for cat in TARGET_CATEGORIES])
    
    logger.info(f"Average Precision (Before): {avg_precision_v1:.3f}")
    logger.info(f"Average Precision (After):  {avg_precision_v2:.3f}")
    logger.info(f"Improvement: {(avg_precision_v2 - avg_precision_v1):.3f} ({(avg_precision_v2/avg_precision_v1 - 1)*100:.1f}%)")
    
    total_fps_v1 = sum(count for _, count in fps_v1)
    total_fps_v2 = sum(count for _, count in fps_v2)
    logger.info(f"\nTotal False Positives (Before): {total_fps_v1}")
    logger.info(f"Total False Positives (After):  {total_fps_v2}")
    if total_fps_v1 > 0:
        logger.info(f"FP Reduction: {total_fps_v1 - total_fps_v2} ({(1 - total_fps_v2/total_fps_v1)*100:.1f}%)")


if __name__ == '__main__':
    main()
