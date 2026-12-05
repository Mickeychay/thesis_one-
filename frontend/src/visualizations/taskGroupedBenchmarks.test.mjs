import assert from 'node:assert/strict';
import test from 'node:test';
import {
  buildDetectionGroup,
  buildRetrievalTierGroup,
  buildSafetyGroup,
  buildScalingAndSensitivityGroup,
} from './taskGroupedBenchmarks.js';

const mockEvaluationSummary = {
  research_evidence: {
    l1_variants: {
      source: 'evaluation_results/l1_variants_evaluation.json',
      baseline: { mode: 'Raw', cases: 101, macro_precision: 0.1969, macro_recall: 0.6241, macro_f1: 0.2548, total_fp: 728, latency_ms_per_case: 1.84 },
      context_gated: { mode: 'Gated', cases: 101, macro_precision: 0.3581, macro_recall: 0.5729, macro_f1: 0.3867, total_fp: 440, latency_ms_per_case: 1.71 },
    },
    l2_model_comparison: {
      source: 'evaluation_results/model_comparison/l2_model_comparison_current.json',
      models: [
        { model: 'h2l/typhoon2-8b-instruct:latest', all_cases: { cases: 101, macro_precision: 0.4047, macro_recall: 0.4873, macro_f1: 0.4245, micro_f1: 0.4129, exact_match_rate: 0.2475, mean_jaccard: 0.4116 }, latency_ms: { median_l2: 25882.46, p95_l2: 91043.21 } },
        { model: 'h2l/typhoon2.1-gemma3-4b:latest', all_cases: { cases: 101, macro_precision: 0.3743, macro_recall: 0.4667, macro_f1: 0.3974, micro_f1: 0.4360, exact_match_rate: 0.1683, mean_jaccard: 0.3500 }, latency_ms: { median_l2: 14147.96, p95_l2: 28019.21 } },
      ],
      pairwise_significance: [
        { metric: 'exact_match', label: 'Exact Match', holm_p: 0.0234, significant_0_05: true },
      ],
    },
    detection_ablation: {
      source: 'evaluation_results/rq1_current/rq1_pairwise_wilcoxon_holm.json',
      family_tests: 30,
      results: [
        { pair: 'No detection vs L1+L2 detection', reference: 'No detection', comparison: 'L1+L2 detection', metric: 'MAP', n_pairs: 101, mean_diff: -0.0595, p_holm: 0.00133, significant_holm: true },
        { pair: 'No detection vs L1+L2 detection', reference: 'No detection', comparison: 'L1+L2 detection', metric: 'MRR', n_pairs: 101, mean_diff: -0.088, p_holm: 0.08, significant_holm: false },
      ],
    },
    polarity_gate_ablation: {
      source: 'evaluation_results/polarity_gate_ablation_20261204.json',
      no_gate: { overall: { accuracy: 0.8218, negation_detection_rate: 0, false_positive_rate: 0, f1_score: 0, total_cases: 101 } },
      with_gate: {
        overall: { accuracy: 0.8812, negation_detection_rate: 0.5556, false_positive_rate: 0.0482, f1_score: 0.625, n_negated: 18, n_positive: 83, total_cases: 101 },
        adversarial_test: { n_cases: 21, target_preservation_rate: 0.9524, false_trigger_contextual_suppression_rate: 0.2, joint_pass_rate: 0.15 },
      },
    },
    rq6_component_ablation: {
      source: 'evaluation_results/ablation_current/rq6_results.csv',
      variants: [
        { variant: 'Full V6', n_cases: 101, 'nDCG@5': 0.3268, 'nDCG@10': 0.4219, MAP: 0.3765, MRR: 0.4495, h2l_mean_top5: 1.0632, rank_changed_at5: 1, rank_changed_at10: 4, significance_ndcg10: null },
        { variant: 'w/o Margin Activation', n_cases: 101, 'nDCG@5': 0.3268, 'nDCG@10': 0.4205, MAP: 0.3766, MRR: 0.4495, h2l_mean_top5: 1.0479, rank_changed_at5: 3, rank_changed_at10: 7, significance_ndcg10: { raw_p: 0.1797, holm_p: 1.0, significant_0_05: false } },
      ],
    },
    oat_parameter_sensitivity: {
      source: 'sensitivity_results/sensitivity_raw.csv',
      mode: 'score_function_oat',
      retrieval_executed: false,
      split: 'train',
      parameters: [
        { parameter: 'ALPHA', label: 'α₀', default_value: 1.0, min_delta_pct: -59.45, max_delta_pct: 227.26, max_abs_delta_pct: 227.26, n_scored: 115 },
      ],
    },
  },
  research_report: {
    doc_scaling: {
      runs: [
        { problem_source: 'detected', top_k: 5, rows: [{ strategy: 'bm25_only', 'nDCG@10': 0.12 }, { strategy: 'h2l-hybrid', 'nDCG@10': 0.25 }] },
        { problem_source: 'detected', top_k: 15, rows: [{ strategy: 'bm25_only', 'nDCG@10': 0.138 }, { strategy: 'h2l-hybrid', 'nDCG@10': 0.2917 }] },
        { problem_source: 'gold', top_k: 15, rows: [{ strategy: 'h2l-hybrid', 'nDCG@10': 0.3935 }] },
      ],
    },
  },
};

const mockVizData = {
  source: { path: 'evaluation_results/proper_eval_current_k15/proper_eval_latest_summary.json', casesPath: 'evaluation_results/proper_eval_current_k15/proper_eval_latest_cases.json' },
  aggregates: [
    { systemId: 'bm25_only', metricId: 'nDCG@10', value: 0.1380 },
    { systemId: 'expand-bm25', metricId: 'nDCG@10', value: 0.2700 },
    { systemId: 'h2l-bm25', metricId: 'nDCG@10', value: 0.2738 },
    { systemId: 'bm25_only', metricId: 'retrieval_time', value: 0.0031 },
    { systemId: 'h2l-bm25', metricId: 'retrieval_time', value: 0.0050 },
    { systemId: 'basic', metricId: 'nDCG@10', value: 0.1978 },
    { systemId: 'expand-hybrid', metricId: 'nDCG@10', value: 0.2912 },
    { systemId: 'h2l-hybrid', metricId: 'nDCG@10', value: 0.2917 },
  ],
  cases: [
    { id: 'ADV_001', values: { bm25_only: { 'nDCG@10': 0.0, 'nDCG@5': 0.0, MAP: 0.0, MRR: 0.0 }, 'h2l-bm25': { 'nDCG@10': 0.1524, 'nDCG@5': 0.0, MAP: 0.025, MRR: 0.2 }, basic: { 'nDCG@10': 0.0 }, 'h2l-hybrid': { 'nDCG@10': 0.5524 } } },
    { id: 'CHILD_001', values: { bm25_only: { 'nDCG@10': 0.4 }, 'h2l-bm25': { 'nDCG@10': 0.4 } } },
  ],
};

test('detection group builds real L1, L2 and RQ1 rows without inventing missing values', () => {
  const empty = buildDetectionGroup(null);
  assert.equal(empty.available, false);

  const built = buildDetectionGroup(mockEvaluationSummary);
  assert.equal(built.available, true);
  assert.equal(built.l1Cards.length, 2);
  assert.equal(built.l2Models[0].shortLabel, 'Typhoon 2 8B');
  assert.equal(built.l2ChartRows.find((r) => r.metric === 'Exact Match').modelA, 24.75);
  assert.equal(built.rq1SummaryRows[0].sigCount, 1);
  assert.equal(built.rq1SummaryRows[0].deltaMap, 0.0595);
});

test('retrieval tier group sorts families by operational latency tier and computes W/T/L', () => {
  const missing = buildRetrievalTierGroup(null, mockEvaluationSummary, 'nDCG@10');
  assert.equal(missing.available, false);

  const built = buildRetrievalTierGroup(mockVizData, mockEvaluationSummary, 'nDCG@10');
  assert.equal(built.available, true);
  assert.equal(built.rows[0].family, 'BM25');
  assert.equal(built.rows[0].wins, 1);
  assert.equal(built.rows[0].ties, 1);
  assert.equal(built.rows[0].losses, 0);
  const hybrid = built.goldComparison.find((r) => r.family === 'Hybrid');
  assert.equal(hybrid.gold, 0.3935);
});

test('safety group extracts polarity gate percentages and ADV* case slice stats', () => {
  const built = buildSafetyGroup(mockVizData, mockEvaluationSummary);
  assert.equal(built.available, true);
  assert.equal(built.advCasesCount, 1);
  assert.equal(built.polarityMetrics.find((m) => m.metric === 'Negation NDR').on, 55.56);
  const bm25Adv = built.advPairRows.find((r) => r.family === 'BM25');
  assert.equal(bm25Adv.wtlNdcg10, '1/0/0');
});

test('scaling and sensitivity group orders K ascending and preserves OAT honesty flags', () => {
  const built = buildScalingAndSensitivityGroup(mockEvaluationSummary, 'nDCG@10');
  assert.equal(built.available, true);
  assert.deepEqual(built.scalingSeries.map((p) => p.topK), [5, 15]);
  assert.equal(built.scalingSeries[1]['h2l-hybrid'], 0.2917);
  assert.equal(built.oatMeta.mode, 'score_function_oat');
  assert.equal(built.oatMeta.retrievalExecuted, false);
});
