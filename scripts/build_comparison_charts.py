#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build Comparison Charts for Phase 1-2
======================================

Generate 2 key comparison visualizations:
1. Timeline visualization - System performance evolution
2. Multi-metric radar chart - Comprehensive system comparison

Usage:
    python scripts/build_comparison_charts.py

Output:
    - output/figures/timeline_comparison.png
    - output/figures/radar_multimetric.png
"""

import json
import logging
from pathlib import Path
from typing import Dict, List

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, RegularPolygon
from matplotlib.path import Path as MplPath
from matplotlib.projections.polar import PolarAxes
from matplotlib.projections import register_projection
from matplotlib.spines import Spine
from matplotlib.transforms import Affine2D

logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output" / "figures"
BENCHMARK_DATA = ROOT / "latest_benchmark_summary.json"

# Color palette
COLORS = {
    'bm25_only': '#94A3B8',      # Gray - baseline
    'naive_rag': '#F87171',      # Red - baseline
    'hyde': '#FB923C',           # Orange - baseline
    'basic': '#FBBF24',          # Yellow - baseline
    'h2l-bm25': '#4ADE80',       # Green - H2L
    'h2l-naive_rag': '#22D3EE',  # Cyan - H2L
    'h2l-hyde': '#A78BFA',       # Purple - H2L
    'h2l-hybrid': '#F472B6',     # Pink - H2L (best)
}

SYSTEM_LABELS = {
    'bm25_only': 'BM25 Only',
    'naive_rag': 'Dense Only',
    'hyde': 'HyDE',
    'basic': 'Hybrid',
    'h2l-bm25': 'H2L + BM25',
    'h2l-naive_rag': 'H2L + Dense',
    'h2l-hyde': 'H2L + HyDE',
    'h2l-hybrid': 'H2L + Hybrid (Best)',
}


def load_benchmark_data() -> Dict:
    """Load benchmark summary JSON"""
    if not BENCHMARK_DATA.exists():
        raise FileNotFoundError(f"Benchmark data not found: {BENCHMARK_DATA}")

    with open(BENCHMARK_DATA, 'r', encoding='utf-8') as f:
        data = json.load(f)

    logger.info(f"✓ Loaded benchmark data: {len(data['aggregates'])} systems")
    return data


def plot_timeline_comparison(data: Dict, output_path: Path):
    """
    Figure 1: Timeline Visualization

    Shows progression: baseline → H2L augmented systems
    X-axis: Systems in evolution order
    Y-axis: nDCG@5 performance
    """
    systems_order = [
        'bm25_only', 'naive_rag', 'hyde', 'basic',
        'h2l-bm25', 'h2l-naive_rag', 'h2l-hyde', 'h2l-hybrid'
    ]

    aggregates = data['aggregates']

    # Extract nDCG@5 means
    ndcg5_values = [aggregates[sys]['nDCG@5']['mean'] for sys in systems_order]
    labels = [SYSTEM_LABELS[sys] for sys in systems_order]
    colors = [COLORS[sys] for sys in systems_order]

    fig, ax = plt.subplots(figsize=(14, 6))

    # Plot line with markers
    x = np.arange(len(systems_order))
    ax.plot(x, ndcg5_values, color='#64748B', linewidth=2, alpha=0.6, zorder=1)
    ax.scatter(x, ndcg5_values, c=colors, s=200, alpha=0.9, edgecolors='white',
               linewidths=2, zorder=3)

    # Annotate values
    for i, (val, label) in enumerate(zip(ndcg5_values, labels)):
        ax.text(i, val + 0.02, f'{val:.3f}', ha='center', va='bottom',
                fontsize=9, fontweight='bold')

    # Add baseline vs H2L separator
    ax.axvline(x=3.5, color='#E11D48', linestyle='--', linewidth=2, alpha=0.5, zorder=0)
    ax.text(1.5, 0.05, 'Baseline Systems', ha='center', fontsize=12,
            fontweight='bold', color='#64748B')
    ax.text(5.5, 0.05, 'H2L-Augmented Systems', ha='center', fontsize=12,
            fontweight='bold', color='#059669')

    # Styling
    ax.set_xlabel('System Evolution', fontsize=13, fontweight='bold')
    ax.set_ylabel('nDCG@5 (Mean)', fontsize=13, fontweight='bold')
    ax.set_title('Timeline: System Performance Evolution\nBaseline → H2L-Augmented',
                 fontsize=15, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=10)
    ax.set_ylim(0, max(ndcg5_values) * 1.15)
    ax.grid(axis='y', alpha=0.3, linestyle='--')

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"✓ Saved timeline chart: {output_path}")
    plt.close()


def radar_factory(num_vars, frame='circle'):
    """
    Create radar chart projection.

    Source: Matplotlib examples
    """
    theta = np.linspace(0, 2*np.pi, num_vars, endpoint=False)

    class RadarAxes(PolarAxes):
        name = 'radar'

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.set_theta_zero_location('N')

        def fill(self, *args, closed=True, **kwargs):
            return super().fill(closed=closed, *args, **kwargs)

        def plot(self, *args, **kwargs):
            lines = super().plot(*args, **kwargs)
            for line in lines:
                self._close_line(line)

        def _close_line(self, line):
            x, y = line.get_data()
            if x[0] != x[-1]:
                x = np.concatenate((x, [x[0]]))
                y = np.concatenate((y, [y[0]]))
                line.set_data(x, y)

        def set_varlabels(self, labels):
            self.set_thetagrids(np.degrees(theta), labels)

        def _gen_axes_patch(self):
            if frame == 'circle':
                return Circle((0.5, 0.5), 0.5)
            elif frame == 'polygon':
                return RegularPolygon((0.5, 0.5), num_vars,
                                     radius=.5, edgecolor="k")
            else:
                raise ValueError("Unknown value for 'frame': %s" % frame)

        def _gen_axes_spines(self):
            if frame == 'circle':
                return super()._gen_axes_spines()
            elif frame == 'polygon':
                spine = Spine(axes=self,
                             spine_type='circle',
                             path=MplPath.unit_regular_polygon(num_vars))
                spine.set_transform(Affine2D().scale(.5).translate(.5, .5)
                                   + self.transAxes)
                return {'polar': spine}
            else:
                raise ValueError("Unknown value for 'frame': %s" % frame)

    register_projection(RadarAxes)
    return theta


def plot_radar_multimetric(data: Dict, output_path: Path):
    """
    Figure 2: Multi-Metric Radar Chart

    Compare systems across multiple metrics:
    - nDCG@5, MAP, MRR, P@5, R@5, F1@5

    Shows 4 key systems: basic, h2l-bm25, h2l-naive_rag, h2l-hybrid
    """
    metrics = ['nDCG@5', 'MAP', 'MRR', 'P@5', 'R@5', 'F1@5']
    metric_labels = ['nDCG@5', 'MAP', 'MRR', 'Precision@5', 'Recall@5', 'F1@5']

    systems_to_compare = ['basic', 'h2l-bm25', 'h2l-naive_rag', 'h2l-hybrid']

    aggregates = data['aggregates']

    # Extract values
    system_values = {}
    for sys in systems_to_compare:
        values = [aggregates[sys][m]['mean'] for m in metrics]
        system_values[sys] = values

    # Create radar chart
    num_vars = len(metrics)
    theta = radar_factory(num_vars, frame='polygon')

    fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(projection='radar'))
    fig.subplots_adjust(top=0.90, bottom=0.10)

    # Plot each system
    for sys in systems_to_compare:
        values = system_values[sys]
        values_closed = values + values[:1]  # Close the polygon
        theta_closed = np.concatenate((theta, [theta[0]]))  # Close theta too
        ax.plot(theta_closed, values_closed, 'o-', linewidth=2, label=SYSTEM_LABELS[sys],
                color=COLORS[sys], alpha=0.8)
        ax.fill(theta_closed, values_closed, alpha=0.15, color=COLORS[sys])

    ax.set_varlabels(metric_labels)
    ax.set_ylim(0, 1.0)
    ax.set_title('Multi-Metric Radar Comparison\nSystem Performance Across 6 Metrics',
                 fontsize=15, fontweight='bold', pad=30)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=11, frameon=True)
    ax.grid(True, linestyle='--', alpha=0.5)

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"✓ Saved radar chart: {output_path}")
    plt.close()


def main():
    logger.info("=" * 60)
    logger.info("Building Comparison Charts (Phase 1-2)")
    logger.info("=" * 60)

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load data
    data = load_benchmark_data()

    # Generate charts
    logger.info("\n[1/2] Generating timeline visualization...")
    plot_timeline_comparison(data, OUTPUT_DIR / "timeline_comparison.png")

    logger.info("\n[2/2] Generating multi-metric radar chart...")
    plot_radar_multimetric(data, OUTPUT_DIR / "radar_multimetric.png")

    logger.info("\n" + "=" * 60)
    logger.info("✅ All charts generated successfully!")
    logger.info(f"   Output directory: {OUTPUT_DIR}")
    logger.info("=" * 60)

    # List generated files
    generated_files = sorted(OUTPUT_DIR.glob("timeline_*.png")) + \
                     sorted(OUTPUT_DIR.glob("radar_*.png"))

    logger.info("\nGenerated files:")
    for f in generated_files:
        size_kb = f.stat().st_size // 1024
        logger.info(f"  - {f.name} ({size_kb} KB)")

    return [str(f.relative_to(ROOT)) for f in generated_files]


if __name__ == '__main__':
    generated = main()
    print("\n" + json.dumps(generated, indent=2))
