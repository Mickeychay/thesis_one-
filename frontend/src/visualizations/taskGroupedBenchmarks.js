/**
 * Pure builders that group recorded H2L evaluation artifacts by Social Work Lab
 * task without ever inventing or interpolating missing values.
 */
import { ATLAS_PAIRS, atlasValue, isRecorded } from './evidenceAtlasData.js';

export const TASK_GROUPS = [
  {
    id: 'detection',
    icon: 'psychology_alt',
    label: 'งานคัดกรอง & สกัดรหัส',
    subtitle: 'L1 Context Gate, เทียบโมเดล L2 (8B vs 4B) และผลแยกชั้น RQ1',
  },
  {
    id: 'retrieval',
    icon: 'bolt',
    label: 'งานค้นคืนตามความเร็ว & สถาปัตยกรรม',
    subtitle: 'จัดกลุ่ม 12 กลยุทธ์ (Base → QE → H2L), Win/Tie/Loss และ Detected vs Gold',
  },
  {
    id: 'safety',
    icon: 'verified_user',
    label: 'งานความปลอดภัยทางบริบท',
    subtitle: 'Polarity Gate (G_neg) และความทนทานต่อเคส Adversarial 21 กรณี',
  },
  {
    id: 'scaling',
    icon: 'tune',
    label: 'ขนาดหลักฐาน & ความไวระบบ',
    subtitle: 'Top-K (5–20), Component Ablation (RQ6) และ OAT Sensitivity Tornado',
  },
];

const LATENCY_TIER_MAP = {
  BM25: { tierLabel: 'Real-time Lexical (<10 ms)', tierTone: 'live', order: 1 },
  Dense: { tierLabel: 'Fast Semantic (~50 ms)', tierTone: 'live', order: 2 },
  HyDE: { tierLabel: 'Generative Query (~6–7 s)', tierTone: 'warning', order: 3 },
  Hybrid: { tierLabel: 'Deep Cross-Encoder (~18–20 s)', tierTone: 'neutral', order: 4 },
};

const shortModelLabel = (modelId = '') => {
  if (modelId.includes('typhoon2-8b')) return 'Typhoon 2 8B';
  if (modelId.includes('gemma3-4b')) return 'Gemma 3 4B';
  return modelId || 'Unknown';
};

export function buildDetectionGroup(evaluationSummary) {
  const evidence = evaluationSummary?.research_evidence || {};
  const l1 = evidence.l1_variants || null;
  const l2 = evidence.l2_model_comparison || null;
  const rq1 = evidence.detection_ablation || null;

  const l1Cards = l1?.baseline && l1?.context_gated
    ? [
        {
          id: 'l1-raw',
          label: l1.baseline.mode || 'L1 Raw Baseline',
          cases: l1.baseline.cases ?? null,
          macroPrecision: isRecorded(l1.baseline.macro_precision) ? l1.baseline.macro_precision : null,
          macroRecall: isRecorded(l1.baseline.macro_recall) ? l1.baseline.macro_recall : null,
          macroF1: isRecorded(l1.baseline.macro_f1) ? l1.baseline.macro_f1 : null,
          totalFp: l1.baseline.total_fp ?? null,
          latencyMs: isRecorded(l1.baseline.latency_ms_per_case) ? l1.baseline.latency_ms_per_case : null,
        },
        {
          id: 'l1-gated',
          label: l1.context_gated.mode || 'L1 Context-Gated',
          cases: l1.context_gated.cases ?? null,
          macroPrecision: isRecorded(l1.context_gated.macro_precision) ? l1.context_gated.macro_precision : null,
          macroRecall: isRecorded(l1.context_gated.macro_recall) ? l1.context_gated.macro_recall : null,
          macroF1: isRecorded(l1.context_gated.macro_f1) ? l1.context_gated.macro_f1 : null,
          totalFp: l1.context_gated.total_fp ?? null,
          latencyMs: isRecorded(l1.context_gated.latency_ms_per_case) ? l1.context_gated.latency_ms_per_case : null,
        },
      ]
    : [];

  const l2Models = Array.isArray(l2?.models)
    ? l2.models.map((entry) => ({
        model: entry.model,
        shortLabel: shortModelLabel(entry.model),
        cases: entry.all_cases?.cases ?? null,
        macroPrecision: entry.all_cases?.macro_precision ?? null,
        macroRecall: entry.all_cases?.macro_recall ?? null,
        macroF1: entry.all_cases?.macro_f1 ?? null,
        microF1: entry.all_cases?.micro_f1 ?? null,
        exactMatch: entry.all_cases?.exact_match_rate ?? null,
        jaccard: entry.all_cases?.mean_jaccard ?? null,
        medianL2Ms: entry.latency_ms?.median_l2 ?? null,
        p95L2Ms: entry.latency_ms?.p95_l2 ?? null,
        meanTotalMs: entry.latency_ms?.mean_total_detection ?? null,
        attemptRate: entry.l2_attempt_rate ?? null,
        degradedRate: entry.l2_degraded_rate ?? null,
        highSeverityFn: entry.high_severity_false_negatives ?? null,
      }))
    : [];

  const l2ChartRows = l2Models.length >= 2
    ? [
        { metric: 'Macro-P', key: 'macroPrecision' },
        { metric: 'Macro-R', key: 'macroRecall' },
        { metric: 'Macro-F1', key: 'macroF1' },
        { metric: 'Micro-F1', key: 'microF1' },
        { metric: 'Exact Match', key: 'exactMatch' },
        { metric: 'Jaccard', key: 'jaccard' },
      ].map((spec) => ({
        metric: spec.metric,
        modelA: isRecorded(l2Models[0][spec.key]) ? Number((l2Models[0][spec.key] * 100).toFixed(2)) : null,
        modelB: isRecorded(l2Models[1][spec.key]) ? Number((l2Models[1][spec.key] * 100).toFixed(2)) : null,
      }))
    : [];

  const l2Significance = Array.isArray(l2?.pairwise_significance) ? l2.pairwise_significance : [];

  const rq1Tests = Array.isArray(rq1?.results) ? rq1.results : [];
  const rq1SummaryRows = rq1Tests
    .filter((row) => row.metric === 'MAP')
    .map((row) => {
      const sibling = rq1Tests.filter((item) => item.pair === row.pair);
      const sigCount = sibling.filter((item) => item.significant_holm === true).length;
      return {
        pair: row.pair,
        reference: row.reference,
        comparison: row.comparison,
        nPairs: row.n_pairs,
        deltaMap: isRecorded(row.mean_diff) ? -row.mean_diff : null,
        holmPMap: isRecorded(row.p_holm) ? row.p_holm : null,
        sigCount,
        totalMetrics: sibling.length,
      };
    });

  return {
    available: l1Cards.length > 0 || l2Models.length > 0 || rq1SummaryRows.length > 0,
    l1Cards,
    l1Source: l1?.source || null,
    l2Models,
    l2ChartRows,
    l2Significance,
    l2Source: l2?.source || null,
    rq1SummaryRows,
    rq1FamilyTests: rq1?.family_tests ?? null,
    rq1Source: rq1?.source || null,
  };
}

export function buildRetrievalTierGroup(vizData, evaluationSummary, metricId = 'nDCG@10') {
  if (!vizData?.aggregates?.length) {
    return { available: false, rows: [], goldComparison: [], metricId, source: null };
  }

  const inferencePairs = evaluationSummary?.research_evidence?.retrieval_inference?.pairs || [];
  const docScalingRuns = evaluationSummary?.research_report?.doc_scaling?.runs || [];
  const detectedRun = docScalingRuns.find((r) => r.problem_source === 'detected' && r.top_k === 15);
  const goldRun = docScalingRuns.find((r) => r.problem_source === 'gold' && r.top_k === 15);

  const goldMap = Object.fromEntries((goldRun?.rows || []).map((row) => [row.strategy, row]));
  const detectedMap = Object.fromEntries((detectedRun?.rows || []).map((row) => [row.strategy, row]));

  const rows = ATLAS_PAIRS.map((pair) => {
    const baseVal = atlasValue(vizData, pair.baseline, metricId);
    const qeVal = atlasValue(vizData, pair.expansion, metricId);
    const h2lVal = atlasValue(vizData, pair.enhanced, metricId);
    const baseTime = atlasValue(vizData, pair.baseline, 'retrieval_time');
    const h2lTime = atlasValue(vizData, pair.enhanced, 'retrieval_time');

    let wins = 0;
    let ties = 0;
    let losses = 0;
    for (const testCase of vizData.cases || []) {
      const a = testCase?.values?.[pair.enhanced]?.[metricId];
      const b = testCase?.values?.[pair.baseline]?.[metricId];
      if (!isRecorded(a) || !isRecorded(b)) continue;
      if (a - b > 1e-9) wins += 1;
      else if (b - a > 1e-9) losses += 1;
      else ties += 1;
    }

    const sigPair = inferencePairs.find((p) => p.baseline === pair.baseline);
    const sigMetric = sigPair?.significance?.[metricId] || sigPair?.significance?.['nDCG@10'] || null;
    const tier = LATENCY_TIER_MAP[pair.family] || { tierLabel: pair.family, tierTone: 'neutral', order: 9 };

    return {
      family: pair.family,
      baselineId: pair.baseline,
      expansionId: pair.expansion,
      enhancedId: pair.enhanced,
      tierLabel: tier.tierLabel,
      tierTone: tier.tierTone,
      order: tier.order,
      baselineScore: baseVal,
      qeScore: qeVal,
      h2lScore: h2lVal,
      deltaTotal: isRecorded(h2lVal) && isRecorded(baseVal) ? h2lVal - baseVal : null,
      deltaFromQe: isRecorded(h2lVal) && isRecorded(qeVal) ? h2lVal - qeVal : null,
      baseTimeSec: baseTime,
      h2lTimeSec: h2lTime,
      wins,
      ties,
      losses,
      holmP: sigMetric?.holm_p ?? null,
      significantHolm: sigMetric?.['significant_at_0.05'] ?? null,
      goldEnhancedScore: goldMap[pair.enhanced]?.[metricId] ?? null,
      detectedEnhancedScore: detectedMap[pair.enhanced]?.[metricId] ?? h2lVal,
    };
  }).sort((a, b) => a.order - b.order);

  const goldComparison = rows
    .filter((row) => isRecorded(row.goldEnhancedScore) || isRecorded(row.detectedEnhancedScore))
    .map((row) => ({
      family: row.family,
      detected: row.detectedEnhancedScore,
      gold: row.goldEnhancedScore,
    }));

  return {
    available: rows.some((row) => isRecorded(row.baselineScore) || isRecorded(row.h2lScore)),
    metricId,
    rows,
    goldComparison,
    source: vizData.source?.path || null,
    casesSource: vizData.source?.casesPath || null,
  };
}

export function buildSafetyGroup(vizData, evaluationSummary) {
  const polarityGate = evaluationSummary?.research_evidence?.polarity_gate_ablation || null;
  const noGate = polarityGate?.no_gate?.overall || null;
  const withGate = polarityGate?.with_gate?.overall || null;
  const advGateWith = polarityGate?.with_gate?.adversarial_test || null;

  const polarityMetrics = noGate && withGate
    ? [
        { metric: 'Accuracy', off: Number((noGate.accuracy * 100).toFixed(2)), on: Number((withGate.accuracy * 100).toFixed(2)) },
        { metric: 'Negation NDR', off: Number((noGate.negation_detection_rate * 100).toFixed(2)), on: Number((withGate.negation_detection_rate * 100).toFixed(2)) },
        { metric: 'False Positive (FPR)', off: Number((noGate.false_positive_rate * 100).toFixed(2)), on: Number((withGate.false_positive_rate * 100).toFixed(2)) },
        { metric: 'F1-score', off: Number((noGate.f1_score * 100).toFixed(2)), on: Number((withGate.f1_score * 100).toFixed(2)) },
      ]
    : [];

  const advCases = (vizData?.cases || []).filter((row) => String(row.id || '').startsWith('ADV'));
  const advPairRows = ATLAS_PAIRS.filter((p) => p.family === 'BM25' || p.family === 'Hybrid').map((pair) => {
    const computeMeanAndWtl = (metric) => {
      let sumBase = 0;
      let sumH2l = 0;
      let count = 0;
      let w = 0;
      let t = 0;
      let l = 0;
      for (const c of advCases) {
        const b = c?.values?.[pair.baseline]?.[metric];
        const h = c?.values?.[pair.enhanced]?.[metric];
        if (!isRecorded(b) || !isRecorded(h)) continue;
        sumBase += b;
        sumH2l += h;
        count += 1;
        if (h - b > 1e-9) w += 1;
        else if (b - h > 1e-9) l += 1;
        else t += 1;
      }
      return {
        n: count,
        baseline: count ? sumBase / count : null,
        h2l: count ? sumH2l / count : null,
        w,
        t,
        l,
      };
    };
    const ndcg10 = computeMeanAndWtl('nDCG@10');
    const ndcg5 = computeMeanAndWtl('nDCG@5');
    const mapStat = computeMeanAndWtl('MAP');
    const mrrStat = computeMeanAndWtl('MRR');
    return {
      family: pair.family,
      n: ndcg10.n,
      ndcg5Baseline: ndcg5.baseline,
      ndcg5H2l: ndcg5.h2l,
      ndcg10Baseline: ndcg10.baseline,
      ndcg10H2l: ndcg10.h2l,
      mapBaseline: mapStat.baseline,
      mapH2l: mapStat.h2l,
      mrrBaseline: mrrStat.baseline,
      mrrH2l: mrrStat.h2l,
      wtlNdcg10: `${ndcg10.w}/${ndcg10.t}/${ndcg10.l}`,
    };
  }).filter((row) => row.n > 0);

  return {
    available: polarityMetrics.length > 0 || advPairRows.length > 0,
    polarityMetrics,
    totalCases: withGate?.total_cases ?? null,
    nNegated: withGate?.n_negated ?? null,
    nPositive: withGate?.n_positive ?? null,
    adversarialGate: advGateWith
      ? {
          nCases: advGateWith.n_cases,
          targetPreservationRate: advGateWith.target_preservation_rate,
          falseTriggerSuppressionRate: advGateWith.false_trigger_contextual_suppression_rate,
          jointPassRate: advGateWith.joint_pass_rate,
        }
      : null,
    polaritySource: polarityGate?.source || null,
    advPairRows,
    advCasesCount: advCases.length,
    advSource: vizData?.source?.casesPath || null,
  };
}

export function buildScalingAndSensitivityGroup(evaluationSummary, metricKey = 'nDCG@10') {
  const docScaling = evaluationSummary?.research_report?.doc_scaling || null;
  const detectedRuns = (docScaling?.runs || [])
    .filter((r) => r.problem_source === 'detected' && Number.isInteger(r.top_k))
    .slice()
    .sort((a, b) => a.top_k - b.top_k);

  const strategiesToPlot = ['bm25_only', 'h2l-bm25', 'basic', 'h2l-hybrid'];
  const scalingSeries = detectedRuns.map((run) => {
    const byStrategy = Object.fromEntries((run.rows || []).map((r) => [r.strategy, r]));
    const point = { k: `Top-${run.top_k}`, topK: run.top_k };
    for (const st of strategiesToPlot) {
      const val = byStrategy[st]?.[metricKey];
      point[st] = isRecorded(val) ? Number(val.toFixed(4)) : null;
    }
    return point;
  });

  const rq6 = evaluationSummary?.research_evidence?.rq6_component_ablation || null;
  const rq6Variants = Array.isArray(rq6?.variants) ? rq6.variants : [];

  const oat = evaluationSummary?.research_evidence?.oat_parameter_sensitivity || null;
  const oatParams = Array.isArray(oat?.parameters)
    ? oat.parameters.map((p) => ({
        parameter: p.parameter,
        label: p.label,
        defaultValue: p.default_value,
        minDeltaPct: p.min_delta_pct,
        maxDeltaPct: p.max_delta_pct,
        maxAbsDeltaPct: p.max_abs_delta_pct,
        nScored: p.n_scored,
      }))
    : [];

  return {
    available: scalingSeries.length > 0 || rq6Variants.length > 0 || oatParams.length > 0,
    metricKey,
    scalingSeries,
    rq6Variants,
    rq6Source: rq6?.source || null,
    oatParams,
    oatMeta: oat
      ? {
          mode: oat.mode,
          retrievalExecuted: oat.retrieval_executed,
          split: oat.split,
          completedAt: oat.completed_at,
          source: oat.source,
        }
      : null,
  };
}
