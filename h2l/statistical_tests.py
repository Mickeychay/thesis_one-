#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Statistical Significance Testing for L1 vs L1+L2
================================================
IEEE-standard statistical tests to validate improvement claims
"""

import json
import numpy as np
from scipy import stats
from typing import Dict, List, Tuple


def load_evaluation_results(path: str = "output/evaluation_results.json") -> Dict:
    """Load evaluation results with per-case metrics"""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def paired_significance_test(
    l1_values: List[float],
    l1l2_values: List[float],
    metric_name: str
) -> Dict:
    """
    Perform paired statistical tests (IEEE standard)

    Returns:
        - t-test / Wilcoxon results
        - Effect size (Cohen's d)
        - Bootstrap 95% CI
    """
    # Convert to numpy
    l1 = np.array(l1_values)
    l1l2 = np.array(l1l2_values)
    diff = l1l2 - l1

    # 1. Normality test (Shapiro-Wilk)
    _, p_shapiro = stats.shapiro(diff)
    is_normal = p_shapiro > 0.05

    # 2. Choose appropriate test
    if is_normal:
        # Paired t-test (parametric)
        stat, p_value = stats.ttest_rel(l1l2, l1)
        test_name = "Paired t-test"
    else:
        # Wilcoxon signed-rank test (non-parametric)
        stat, p_value = stats.wilcoxon(l1l2, l1, alternative='two-sided')
        test_name = "Wilcoxon signed-rank"

    # 3. Effect size (Cohen's d)
    mean_diff = np.mean(diff)
    std_diff = np.std(diff, ddof=1)
    cohens_d = mean_diff / std_diff if std_diff > 0 else 0.0

    # Effect size interpretation
    if abs(cohens_d) < 0.2:
        effect_interp = "negligible"
    elif abs(cohens_d) < 0.5:
        effect_interp = "small"
    elif abs(cohens_d) < 0.8:
        effect_interp = "medium"
    else:
        effect_interp = "large"

    # 4. Bootstrap 95% CI
    n_bootstrap = 10000
    bootstrap_diffs = []
    for _ in range(n_bootstrap):
        indices = np.random.choice(len(diff), size=len(diff), replace=True)
        bootstrap_diffs.append(np.mean(diff[indices]))

    ci_lower = np.percentile(bootstrap_diffs, 2.5)
    ci_upper = np.percentile(bootstrap_diffs, 97.5)

    # 5. Determine significance
    is_significant = p_value < 0.05

    return {
        'metric': metric_name,
        'test': test_name,
        'statistic': float(stat),
        'p_value': float(p_value),
        'is_significant': is_significant,
        'mean_improvement': float(mean_diff),
        'cohens_d': float(cohens_d),
        'effect_size': effect_interp,
        'ci_95': (float(ci_lower), float(ci_upper)),
        'ci_includes_zero': ci_lower <= 0 <= ci_upper,
        'n_pairs': len(l1),
    }


def mcnemar_test(l1_correct: List[bool], l1l2_correct: List[bool]) -> Dict:
    """
    McNemar's test for paired binary outcomes (correctness per case)
    Specifically for classification improvements
    """
    # Build contingency table
    # [[both_correct, l1_only_correct],
    #  [l1l2_only_correct, both_incorrect]]

    both_correct = sum(1 for a, b in zip(l1_correct, l1l2_correct) if a and b)
    l1_only = sum(1 for a, b in zip(l1_correct, l1l2_correct) if a and not b)
    l1l2_only = sum(1 for a, b in zip(l1_correct, l1l2_correct) if not a and b)
    both_incorrect = sum(1 for a, b in zip(l1_correct, l1l2_correct) if not a and not b)

    # McNemar's test
    # Only considers discordant pairs (b and c)
    if (l1_only + l1l2_only) == 0:
        return {
            'test': 'McNemar',
            'p_value': 1.0,
            'is_significant': False,
            'note': 'No discordant pairs',
            'contingency': {
                'both_correct': both_correct,
                'l1_only_correct': l1_only,
                'l1l2_only_correct': l1l2_only,
                'both_incorrect': both_incorrect,
            }
        }

    # Manual McNemar test (chi-square approximation)
    # Test statistic: (b - c)^2 / (b + c)
    # where b = l1_only, c = l1l2_only
    if l1_only + l1l2_only > 0:
        statistic = (abs(l1_only - l1l2_only) - 1) ** 2 / (l1_only + l1l2_only)  # continuity correction
        p_value = 1 - stats.chi2.cdf(statistic, df=1)
    else:
        statistic = 0.0
        p_value = 1.0

    return {
        'test': 'McNemar (chi-square)',
        'statistic': float(statistic),
        'p_value': float(p_value),
        'is_significant': p_value < 0.05,
        'contingency': {
            'both_correct': both_correct,
            'l1_only_correct': l1_only,
            'l1l2_only_correct': l1l2_only,
            'both_incorrect': both_incorrect,
        }
    }


def run_all_tests(results: Dict) -> Dict:
    """Run comprehensive statistical tests"""

    l1_metrics = results['l1_metrics']
    l1l2_metrics = results['l1l2_metrics']

    # Extract per-case metrics
    l1_cases = {c['case_id']: c for c in l1_metrics['per_case']}
    l1l2_cases = {c['case_id']: c for c in l1l2_metrics['per_case']}

    # Align cases
    case_ids = sorted(set(l1_cases.keys()) & set(l1l2_cases.keys()))

    # Extract metric arrays
    metrics_to_test = ['precision', 'recall', 'f1']
    l1_arrays = {m: [] for m in metrics_to_test}
    l1l2_arrays = {m: [] for m in metrics_to_test}

    for case_id in case_ids:
        for metric in metrics_to_test:
            l1_arrays[metric].append(l1_cases[case_id][metric])
            l1l2_arrays[metric].append(l1l2_cases[case_id][metric])

    # Run paired tests
    test_results = {}
    for metric in metrics_to_test:
        test_results[metric] = paired_significance_test(
            l1_arrays[metric],
            l1l2_arrays[metric],
            metric
        )

    # McNemar test for binary correctness
    # Define "correct" as F1 > 0.5
    l1_correct = [l1_cases[cid]['f1'] > 0.5 for cid in case_ids]
    l1l2_correct = [l1l2_cases[cid]['f1'] > 0.5 for cid in case_ids]

    mcnemar_result = mcnemar_test(l1_correct, l1l2_correct)
    test_results['mcnemar'] = mcnemar_result

    return {
        'statistical_tests': test_results,
        'n_cases': len(case_ids),
        'summary': {
            'any_significant': any(r.get('is_significant', False)
                                 for r in test_results.values()),
            'metrics_tested': metrics_to_test,
        }
    }


def print_results(test_results: Dict):
    """Print IEEE-style statistical results"""

    print("\n" + "=" * 80)
    print("STATISTICAL SIGNIFICANCE ANALYSIS (IEEE Standard)")
    print("=" * 80)

    print(f"\nSample Size: n = {test_results['n_cases']} paired cases")

    print("\n" + "-" * 80)
    print("Paired Tests: L1+L2 vs L1-Only")
    print("-" * 80)

    for metric, result in test_results['statistical_tests'].items():
        if metric == 'mcnemar':
            continue

        print(f"\n📊 {metric.upper()}")
        print(f"  Test: {result['test']}")
        print(f"  Mean improvement: {result['mean_improvement']:+.4f}")
        print(f"  95% CI: [{result['ci_95'][0]:.4f}, {result['ci_95'][1]:.4f}]")
        print(f"  p-value: {result['p_value']:.4f} {'✅ Significant' if result['is_significant'] else '❌ Not significant'}")
        print(f"  Effect size (Cohen's d): {result['cohens_d']:.4f} ({result['effect_size']})")

        if result['ci_includes_zero']:
            print(f"  ⚠️  CI includes zero → improvement uncertain")

    # McNemar
    mcnemar = test_results['statistical_tests'].get('mcnemar', {})
    if mcnemar:
        print(f"\n📊 BINARY CORRECTNESS (F1 > 0.5)")
        print(f"  Test: {mcnemar['test']}")
        print(f"  p-value: {mcnemar['p_value']:.4f} {'✅ Significant' if mcnemar['is_significant'] else '❌ Not significant'}")

        if 'contingency' in mcnemar:
            cont = mcnemar['contingency']
            print(f"\n  Contingency Table:")
            print(f"    Both correct:      {cont['both_correct']}")
            print(f"    L1 only correct:   {cont['l1_only_correct']}")
            print(f"    L1+L2 only correct: {cont['l1l2_only_correct']}")
            print(f"    Both incorrect:    {cont['both_incorrect']}")

    print("\n" + "=" * 80)
    print("INTERPRETATION FOR IEEE PAPER")
    print("=" * 80)

    any_sig = test_results['summary']['any_significant']

    if any_sig:
        print("\n✅ Some improvements are statistically significant")
        print("   → Can claim improvement with p < 0.05")
    else:
        print("\n❌ NO statistically significant improvements found")
        print("   → Cannot claim L2 provides meaningful improvement")
        print("   → IEEE reviewers will likely reject this result")

    # Check effect sizes
    for metric, result in test_results['statistical_tests'].items():
        if metric == 'mcnemar':
            continue
        if result['effect_size'] in ['medium', 'large']:
            print(f"\n✅ {metric.upper()}: {result['effect_size']} effect size")
            print(f"   → Practical significance despite statistical result")

    print("\n💡 RECOMMENDATION:")
    if not any_sig:
        print("   Current L2 contribution is too small for IEEE publication.")
        print("   Options:")
        print("   1. Improve L2 methodology to increase effect")
        print("   2. Reframe contribution (not about metrics, but about reliability)")
        print("   3. Add real-world validation showing qualitative improvements")
    else:
        print("   Statistical tests support L2 contribution.")
        print("   But still need real-world validation for IEEE acceptance.")


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Statistical Significance Testing')
    parser.add_argument('--results', default='output/evaluation_results.json',
                       help='Path to evaluation results')
    parser.add_argument('--output', default='output/statistical_tests.json',
                       help='Save test results to JSON')

    args = parser.parse_args()

    # Load results
    print("📂 Loading evaluation results...")
    results = load_evaluation_results(args.results)

    # Run tests
    print("🔬 Running statistical tests...")
    test_results = run_all_tests(results)

    # Print results
    print_results(test_results)

    # Save to JSON (convert numpy bool to Python bool)
    def convert_to_serializable(obj):
        if isinstance(obj, np.bool_):
            return bool(obj)
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, dict):
            return {k: convert_to_serializable(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [convert_to_serializable(item) for item in obj]
        return obj

    serializable_results = convert_to_serializable(test_results)

    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(serializable_results, f, ensure_ascii=False, indent=2)

    print(f"\n💾 Results saved to: {args.output}")


if __name__ == "__main__":
    main()
