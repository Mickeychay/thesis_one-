"""
Data preparation script for Small Multiples visualization
Computes mean scores, 95% CI, and statistical significance
"""

import json
import argparse
from pathlib import Path
from typing import Dict, List, Any
import numpy as np
from scipy import stats
from tqdm import tqdm


def bootstrap_ci(scores: List[float], n_bootstrap: int = 1000, alpha: float = 0.05) -> tuple:
    """
    Compute 95% confidence interval via bootstrap

    Args:
        scores: List of per-case scores
        n_bootstrap: Number of bootstrap samples
        alpha: Significance level (0.05 for 95% CI)

    Returns:
        (lower_bound, upper_bound)
    """
    bootstrapped_means = []
    n = len(scores)

    for _ in range(n_bootstrap):
        sample = np.random.choice(scores, size=n, replace=True)
        bootstrapped_means.append(np.mean(sample))

    lower = np.percentile(bootstrapped_means, alpha/2 * 100)
    upper = np.percentile(bootstrapped_means, (1 - alpha/2) * 100)

    return (lower, upper)


def paired_t_test(scores_a: List[float], scores_b: List[float]) -> tuple:
    """
    Perform paired t-test

    Returns:
        (t_statistic, p_value)
    """
    return stats.ttest_rel(scores_a, scores_b)


def significance_to_stars(p_value: float) -> str:
    """Convert p-value to significance stars"""
    if p_value < 0.001:
        return '***'
    elif p_value < 0.01:
        return '**'
    elif p_value < 0.05:
        return '*'
    else:
        return None


def prepare_small_multiples_data(
    input_file: Path,
    output_file: Path,
    baseline_system: str = 'H2L'
):
    """
    Prepare data for Small Multiples visualization

    Args:
        input_file: Path to evaluation results JSON
        output_file: Path to output visualization data
        baseline_system: System to compare against (default: H2L)
    """
    print(f"Loading evaluation results from {input_file}...")
    with open(input_file, 'r', encoding='utf-8') as f:
        results = json.load(f)

    # Extract systems and metrics
    systems_data = results.get('systems', [])
    metrics_data = results.get('metrics', ['ndcg@15', 'map@15', 'mrr'])
    per_case_scores = results.get('per_case_scores', {})

    # System info
    systems = [
        {'id': 'bm25', 'name': 'BM25', 'color': '#64748B', 'order': 0},
        {'id': 'dense', 'name': 'Dense', 'color': '#6366F1', 'order': 1},
        {'id': 'hyde', 'name': 'HyDE', 'color': '#8B5CF6', 'order': 2},
        {'id': 'hybrid', 'name': 'Hybrid', 'color': '#F59E0B', 'order': 3},
        {'id': 'h2l', 'name': 'H2L', 'color': '#22D3EE', 'order': 4},
    ]

    # Prepare metrics
    metrics = []

    for metric_name in tqdm(metrics_data, desc="Processing metrics"):
        metric_id = metric_name.replace('@', '_').lower()

        # Get scores for each system
        scores_by_system = {}
        for system in systems:
            system_id = system['id']
            scores = per_case_scores.get(system_id, {}).get(metric_name, [])
            if scores:
                scores_by_system[system_id] = scores

        # Compute statistics
        metric_scores = []
        baseline_scores = scores_by_system.get(baseline_system.lower())

        for system in systems:
            system_id = system['id']
            scores = scores_by_system.get(system_id, [])

            if not scores:
                continue

            mean = float(np.mean(scores))
            ci_lower, ci_upper = bootstrap_ci(scores)

            # Statistical significance vs baseline
            significance = None
            if baseline_scores and system_id != baseline_system.lower():
                _, p_value = paired_t_test(scores, baseline_scores)
                significance = significance_to_stars(p_value)

            metric_scores.append({
                'systemId': system_id,
                'mean': mean,
                'ci95Lower': float(ci_lower),
                'ci95Upper': float(ci_upper),
                'significance': significance,
                'perCaseScores': scores  # Optional: include for drill-down
            })

        # Define thresholds based on metric type
        if 'ndcg' in metric_name.lower():
            thresholds = [
                {'value': 0.45, 'label': 'Good prioritization', 'color': '#10B981'},
                {'value': 0.35, 'label': 'Acceptable', 'color': '#F59E0B'},
            ]
            y_domain = [0.0, 1.0]
            description = 'Ranking quality with position discount'
        elif 'map' in metric_name.lower():
            thresholds = [
                {'value': 0.30, 'label': 'High precision', 'color': '#10B981'},
                {'value': 0.20, 'label': 'Usable', 'color': '#F59E0B'},
            ]
            y_domain = [0.0, 0.5]
            description = 'Average precision across all relevant documents'
        elif 'mrr' in metric_name.lower():
            thresholds = [
                {'value': 0.60, 'label': 'Fast discovery', 'color': '#10B981'},
                {'value': 0.40, 'label': 'Moderate speed', 'color': '#F59E0B'},
            ]
            y_domain = [0.0, 1.0]
            description = 'Reciprocal rank of first relevant document'
        else:
            thresholds = []
            y_domain = [0.0, 1.0]
            description = metric_name

        metrics.append({
            'id': metric_id,
            'name': metric_name.upper(),
            'description': description,
            'yDomain': y_domain,
            'thresholds': thresholds,
            'clinicalInterpretation': f'Clinical interpretation for {metric_name}',
            'scores': metric_scores
        })

    # Prepare final output
    output_data = {
        'systems': systems,
        'metrics': metrics,
        'improvementSlope': {
            'fromSystemId': 'hybrid',
            'toSystemId': 'h2l',
            'showByDefault': True
        }
    }

    # Write output
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Successfully wrote visualization data to {output_file}")
    print(f"   - {len(systems)} systems")
    print(f"   - {len(metrics)} metrics")
    print(f"   - Ready for RetrievalMetricsSmallMultiples component")


def main():
    parser = argparse.ArgumentParser(
        description='Prepare data for Small Multiples visualization'
    )
    parser.add_argument(
        '--input',
        type=Path,
        required=True,
        help='Input evaluation results JSON file'
    )
    parser.add_argument(
        '--output',
        type=Path,
        default=Path('public/data/retrieval_metrics_viz.json'),
        help='Output visualization data JSON file'
    )
    parser.add_argument(
        '--baseline',
        type=str,
        default='H2L',
        help='Baseline system for significance testing'
    )

    args = parser.parse_args()

    prepare_small_multiples_data(
        input_file=args.input,
        output_file=args.output,
        baseline_system=args.baseline
    )


if __name__ == '__main__':
    main()
