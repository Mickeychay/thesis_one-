/**
 * Mock Evaluation Results Generator
 * Generates realistic system performance data for 226 cases
 */

import type { HeatmapCase, SystemPerformance } from './heatmapDataService';

const SYSTEMS = [
  'bm25_only',
  'naive_rag',
  'hyde',
  'basic',
  'h2l-bm25',
  'h2l-naive_rag',
  'h2l-hyde',
  'h2l-hybrid',
];

/**
 * Generate mock system performances based on case characteristics
 */
export function generateMockPerformances(
  caseData: any,
  caseIndex: number
): Record<string, SystemPerformance> {
  const performances: Record<string, SystemPerformance> = {};

  // Factors affecting retrieval difficulty
  const complexity = caseData.complexity || 'moderate';
  const problemCount = caseData.expected_diagnosis?.problem_list?.length || 2;
  const isNegated = caseData.is_negated || false;

  // Complexity scores
  const complexityScores = {
    simple: 0.3,
    moderate: 0.6,
    complex: 0.9,
  };
  const complexityFactor = complexityScores[complexity as keyof typeof complexityScores] || 0.5;

  // Base performance (seed varies by case for consistency)
  const seed = (caseIndex * 7) % 100;
  const baseNdcg = 0.25 + (seed / 200); // 0.25 to 0.75

  // System capabilities
  const systemCapabilities = {
    bm25_only: { base: 0.0, complexity_handling: -0.1, negation_handling: -0.15 },
    naive_rag: { base: -0.02, complexity_handling: -0.05, negation_handling: -0.1 },
    hyde: { base: -0.05, complexity_handling: -0.08, negation_handling: -0.12 },
    basic: { base: -0.01, complexity_handling: -0.06, negation_handling: -0.1 },
    'h2l-bm25': { base: 0.03, complexity_handling: 0.12, negation_handling: 0.15 },
    'h2l-naive_rag': { base: 0.02, complexity_handling: 0.10, negation_handling: 0.12 },
    'h2l-hyde': { base: 0.01, complexity_handling: 0.08, negation_handling: 0.10 },
    'h2l-hybrid': { base: 0.05, complexity_handling: 0.15, negation_handling: 0.18 },
  };

  // Calculate performance for each system
  SYSTEMS.forEach((systemId, index) => {
    const capability = systemCapabilities[systemId as keyof typeof systemCapabilities];

    // Calculate nDCG
    let ndcg = baseNdcg + capability.base;

    // Complex cases favor H2L systems
    if (complexity === 'complex') {
      ndcg += capability.complexity_handling * complexityFactor;
    }

    // Negated cases benefit from H2L negation handling
    if (isNegated) {
      ndcg += capability.negation_handling;
    }

    // Multiple problems favor better systems
    const problemFactor = Math.min(problemCount / 5, 1);
    ndcg += capability.complexity_handling * problemFactor * 0.3;

    // Add small random variation
    const variation = ((seed + index * 13) % 20 - 10) / 200; // -0.05 to 0.05
    ndcg += variation;

    // Clamp to valid range
    ndcg = Math.max(0, Math.min(1, ndcg));

    // Calculate delta vs baseline (bm25_only)
    const baselineNdcg = performances['bm25_only']?.ndcg || baseNdcg;
    const delta = ndcg - baselineNdcg;

    performances[systemId] = {
      system_name: formatSystemName(systemId),
      ndcg: parseFloat(ndcg.toFixed(3)),
      delta_vs_baseline: parseFloat(delta.toFixed(3)),
      rank_among_systems: index + 1, // Will be recalculated
      is_significant: Math.abs(delta) > 0.1,
    };
  });

  // Recalculate ranks based on actual nDCG
  const sortedSystems = Object.entries(performances)
    .sort((a, b) => b[1].ndcg - a[1].ndcg);

  sortedSystems.forEach(([systemId, perf], index) => {
    performances[systemId].rank_among_systems = index + 1;
  });

  return performances;
}

/**
 * Calculate detection quality based on problem list
 */
export function calculateDetectionQuality(
  problemList: any[],
  complexity: string
): { f1_score: number; glyph: string; precision?: number; recall?: number } {
  // Base F1 depends on complexity
  const baseF1 = {
    simple: 0.85,
    moderate: 0.70,
    complex: 0.55,
  }[complexity] || 0.70;

  // Adjust for problem count
  const problemCount = problemList.length;
  const countPenalty = Math.max(0, (problemCount - 2) * 0.05);

  const f1_score = Math.max(0.3, Math.min(1, baseF1 - countPenalty));
  const precision = Math.min(1, f1_score + 0.1);
  const recall = Math.max(0, f1_score - 0.05);

  // Glyph based on F1
  const glyph = f1_score >= 0.8 ? '✓' : f1_score >= 0.6 ? '~' : '✗';

  return {
    f1_score: parseFloat(f1_score.toFixed(3)),
    glyph,
    precision: parseFloat(precision.toFixed(3)),
    recall: parseFloat(recall.toFixed(3)),
  };
}

/**
 * Calculate difficulty score
 */
export function calculateDifficultyScore(
  complexity: string,
  problemCount: number,
  isNegated: boolean
): number {
  const complexityScore = {
    simple: 0.3,
    moderate: 0.6,
    complex: 0.9,
  }[complexity] || 0.5;

  const problemFactor = Math.min(problemCount / 5, 1);
  const negationPenalty = isNegated ? 0.15 : 0;

  const difficulty = (complexityScore + problemFactor) / 2 + negationPenalty;

  return parseFloat(Math.min(1, difficulty).toFixed(2));
}

/**
 * Format system ID to display name
 */
function formatSystemName(systemId: string): string {
  const nameMap: Record<string, string> = {
    bm25_only: 'BM25 Only',
    naive_rag: 'Naive RAG',
    hyde: 'HyDE',
    basic: 'Basic',
    'h2l-bm25': 'H2L+BM25',
    'h2l-naive_rag': 'H2L+RAG',
    'h2l-hyde': 'H2L+HyDE',
    'h2l-hybrid': 'H2L Hybrid',
  };
  return nameMap[systemId] || systemId;
}
