"""
Data preparation script for Enhanced Heatmap visualization
Processes detection, retrieval, and evaluation data
"""

import json
import argparse
from pathlib import Path
from typing import Dict, List, Any
import numpy as np
from scipy import stats
from tqdm import tqdm


def compute_difficulty_score(
    gold_doc_count: int,
    keyword_idf_avg: float,
    negation_density: float
) -> float:
    """
    Compute case difficulty score (0-1)

    Formula: 0.4*(1 - gold_docs/10) + 0.3*keyword_idf/8 + 0.3*negation_density/0.5
    """
    gold_component = 0.4 * (1 - min(gold_doc_count, 10) / 10)
    idf_component = 0.3 * min(keyword_idf_avg, 8) / 8
    negation_component = 0.3 * min(negation_density, 0.5) / 0.5

    return max(0.0, min(1.0, gold_component + idf_component + negation_component))


def get_detection_glyph(f1_score: float) -> str:
    """Get detection quality glyph"""
    if f1_score >= 0.8:
        return '✓'
    elif f1_score >= 0.5:
        return '⚠'
    else:
        return '✗'


def prepare_heatmap_data(
    detection_file: Path,
    retrieval_file: Path,
    evaluation_file: Path,
    output_file: Path
):
    """
    Prepare data for Enhanced Heatmap visualization

    Args:
        detection_file: L1/L2 detection snapshot JSON
        retrieval_file: Retrieval qrels JSON
        evaluation_file: Evaluation results JSON
        output_file: Output visualization data JSON
    """
    print(f"Loading detection snapshot from {detection_file}...")
    with open(detection_file, 'r', encoding='utf-8') as f:
        detection_data = json.load(f)

    print(f"Loading retrieval results from {retrieval_file}...")
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        retrieval_data = json.load(f)

    print(f"Loading evaluation results from {evaluation_file}...")
    with open(evaluation_file, 'r', encoding='utf-8') as f:
        evaluation_data = json.load(f)

    # Extract systems
    systems = evaluation_data.get('systems', ['BM25', 'Dense', 'HyDE', 'Hybrid', 'H2L'])
    baseline_system = 'BM25'

    # Process cases
    cases = []
    category_aggregates = {}

    for case_id, case_data in tqdm(detection_data.items(), desc="Processing cases"):
        # Skip if not in retrieval results
        if case_id not in retrieval_data:
            continue

        # Extract detection info
        detected_codes = []
        for code_data in case_data.get('detected_codes', []):
            detected_codes.append({
                'code': code_data.get('code', ''),
                'label': code_data.get('name', ''),
                'severity': code_data.get('severity', 3),
                'confidence': code_data.get('confidence', 0.5)
            })

        # Compute detection quality
        detection_quality = case_data.get('detection_quality', {})
        f1_score = detection_quality.get('f1_score', 0.0)

        # Extract metadata
        metadata = {
            'case_id': case_id,
            'narrative_excerpt': case_data.get('narrative_excerpt', '')[:200] + '...',
            'gold_doc_count': case_data.get('gold_doc_count', 5),
            'keyword_idf_avg': case_data.get('keyword_idf_avg', 3.0),
            'negation_density': case_data.get('negation_density', 0.1),
            'difficulty_score': 0.0,
            'severity_band': max([c['severity'] for c in detected_codes]) if detected_codes else 2,
            'problem_category': case_data.get('problem_category', 'Other')
        }

        # Compute difficulty
        metadata['difficulty_score'] = compute_difficulty_score(
            metadata['gold_doc_count'],
            metadata['keyword_idf_avg'],
            metadata['negation_density']
        )

        # System performances
        case_retrieval = retrieval_data[case_id]
        system_performances = {}
        baseline_ndcg = case_retrieval.get(baseline_system, {}).get('ndcg', 0.0)

        for system in systems:
            perf = case_retrieval.get(system, {})
            ndcg = perf.get('ndcg', 0.0)
            delta = ndcg - baseline_ndcg

            system_performances[system] = {
                'system_name': system,
                'ndcg': ndcg,
                'map': perf.get('map', 0.0),
                'mrr': perf.get('mrr', 0.0),
                'delta_vs_baseline': delta,
                'rank_among_systems': 0,  # Will compute later
                'is_significant': abs(delta) > 0.05  # Simple threshold
            }

        # Compute ranks
        sorted_systems = sorted(
            system_performances.items(),
            key=lambda x: x[1]['ndcg'],
            reverse=True
        )
        for rank, (system, perf) in enumerate(sorted_systems, 1):
            system_performances[system]['rank_among_systems'] = rank

        # Assemble case row
        case_row = {
            'metadata': metadata,
            'detected_codes': detected_codes,
            'detection_quality': {
                'f1_score': f1_score,
                'glyph': get_detection_glyph(f1_score)
            },
            'system_performances': system_performances,
            'top_retrieved_docs': case_retrieval.get('top_docs', [])[:3],
            'explanation': case_data.get('explanation', '')
        }

        cases.append(case_row)

        # Aggregate by category
        category = metadata['problem_category']
        if category not in category_aggregates:
            category_aggregates[category] = {
                'category_name': category,
                'case_count': 0,
                'avg_delta_improvement': 0.0,
                'severity_distribution': {2: 0, 3: 0, 4: 0, 5: 0}
            }

        category_aggregates[category]['case_count'] += 1
        category_aggregates[category]['severity_distribution'][metadata['severity_band']] += 1

        # Average delta for H2L vs baseline
        h2l_delta = system_performances.get('H2L', {}).get('delta_vs_baseline', 0.0)
        category_aggregates[category]['avg_delta_improvement'] += h2l_delta

    # Finalize category aggregates
    for category, agg in category_aggregates.items():
        if agg['case_count'] > 0:
            agg['avg_delta_improvement'] /= agg['case_count']

    # Prepare output
    output_data = {
        'cases': cases,
        'systems': systems,
        'baseline_system': baseline_system,
        'category_aggregates': list(category_aggregates.values())
    }

    # Write output
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)

    print(f"\n✅ Successfully wrote heatmap data to {output_file}")
    print(f"   - {len(cases)} cases")
    print(f"   - {len(systems)} systems")
    print(f"   - {len(category_aggregates)} problem categories")
    print(f"   - Ready for ClinicalRetrievalHeatmap component")


def main():
    parser = argparse.ArgumentParser(
        description='Prepare data for Enhanced Heatmap visualization'
    )
    parser.add_argument(
        '--detection',
        type=Path,
        required=True,
        help='Detection snapshot JSON file'
    )
    parser.add_argument(
        '--retrieval',
        type=Path,
        required=True,
        help='Retrieval qrels JSON file'
    )
    parser.add_argument(
        '--evaluation',
        type=Path,
        required=True,
        help='Evaluation results JSON file'
    )
    parser.add_argument(
        '--output',
        type=Path,
        default=Path('public/data/heatmap_data.json'),
        help='Output visualization data JSON file'
    )

    args = parser.parse_args()

    prepare_heatmap_data(
        detection_file=args.detection,
        retrieval_file=args.retrieval,
        evaluation_file=args.evaluation,
        output_file=args.output
    )


if __name__ == '__main__':
    main()
