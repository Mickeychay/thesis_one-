import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { pairedCaseOutcomes } from '../visualizations/caseOutcomes.js';
import {
  fetchVisualizationData,
  formatMetricValue,
  getMetricReading,
  normalizeEvaluationData,
} from './evaluationData.js';

const fixture = () => ({
  status: 'success',
  data: {
    aggregates: {
      basic: { MAP: { mean: 0, n: 2 }, 'nDCG@5': { mean: 0.25, n: 2 } },
      'h2l-hybrid': { MAP: { mean: 0.5, n: 2 }, 'nDCG@5': { mean: null, n: 0 } },
    },
    per_strategy: {
      basic: [
        { case_id: 'CASE_A', category: 'เด็ก', metrics: { MAP: 0, 'nDCG@5': 0.5, total_relevant_source: 'retrieved_only' } },
        { case_id: 'CASE_B', metrics: { MAP: 0, 'nDCG@5': 0 } },
      ],
      'h2l-hybrid': [{ case_id: 'CASE_A', metrics: { MAP: 0.5 } }],
    },
    metadata: { benchmark_source: 'evaluation_results/selected_summary.json', cases_source: 'evaluation_results/selected_cases.json', timestamp: '2026-01-01T00:00:00Z', num_cases: 2, split: 'test', top_k: 15 },
    freshness: { benchmark_current: false, interpretation: 'taxonomy hash does not match' },
  },
});

test('keeps measured zero distinct from missing and never invents k=15 from k=5', () => {
  const result = normalizeEvaluationData(fixture());
  assert.equal(result.aggregates.find(x => x.systemId === 'basic' && x.metricId === 'MAP').value, 0);
  assert.equal(result.aggregates.find(x => x.systemId === 'h2l-hybrid' && x.metricId === 'nDCG@5').value, null);
  assert.equal(result.cases.find(x => x.id === 'CASE_B').values['h2l-hybrid'].MAP, null);
  assert.equal(result.cases.find(x => x.id === 'CASE_A').values.basic.MAP, 0);
  assert.equal(result.metrics.some(x => x.id === 'nDCG@15'), false);
  assert.equal(result.source.datasetSize, 2);
  assert.equal(result.source.timestamp, '2026-01-01T00:00:00Z');
  assert.ok(result.warnings.some(x => x.includes('taxonomy hash does not match')));
  assert.ok(result.warnings.some(x => x.includes('retrieved_only')));
  assert.equal(formatMetricValue(null, 'MAP'), '—');
  assert.notEqual(formatMetricValue(0, 'MAP'), '—');
});

test('rejects invalid numbers without coercing, clamping, or replacing them with defaults', () => {
  const payload = fixture();
  payload.data.aggregates.basic.MAP.mean = '0.8';
  payload.data.aggregates.basic['nDCG@5'].mean = 1.2;
  payload.data.per_strategy.basic[0].metrics.MAP = Infinity;
  const result = normalizeEvaluationData(payload);
  assert.equal(result.aggregates.find(x => x.systemId === 'basic' && x.metricId === 'MAP').value, null);
  assert.equal(result.aggregates.find(x => x.systemId === 'basic' && x.metricId === 'nDCG@5').value, null);
  assert.equal(result.cases[0].values.basic.MAP, null);
  assert.ok(result.warnings.some(x => x.includes('ช่วง')));
});

test('empty artifacts remain empty without fake cases, scores, timestamps, or uncertainty', () => {
  const result = normalizeEvaluationData({ status: 'success', data: { aggregates: {}, metadata: {} } });
  assert.deepEqual(result.systems, []);
  assert.deepEqual(result.metrics, []);
  assert.deepEqual(result.aggregates, []);
  assert.deepEqual(result.cases, []);
  assert.equal(result.source.datasetSize, null);
  assert.equal(result.source.timestamp, null);
  assert.equal(result.source.caseLevelAvailable, false);
  const missing = normalizeEvaluationData({ status: 'missing', data: { aggregates: {}, metadata: {} } });
  assert.deepEqual(missing.aggregates, []);
  assert.deepEqual(missing.cases, []);
  assert.throws(() => normalizeEvaluationData({ status: 'error', data: {} }), /artifact/i);
  assert.throws(() => normalizeEvaluationData(null), /artifact/i);
});

test('repeated observations aggregate only within the same recorded case and system', () => {
  const payload = fixture();
  payload.data.per_strategy.basic.push({ case_id: 'CASE_A', metrics: { MAP: 1 } });
  const result = normalizeEvaluationData(payload);
  const row = result.cases.find(x => x.id === 'CASE_A');
  assert.equal(row.values.basic.MAP, 0.5);
  assert.equal(row.counts.basic.MAP, 2);
  assert.equal(row.counts['h2l-hybrid'].MAP, 1);
  assert.equal(result.cases.length, 2);
  assert.ok(result.warnings.some(x => x.includes('เฉลี่ย')));
  // The recorded aggregate is not silently recomputed from a different sample.
  assert.equal(result.aggregates.find(x => x.systemId === 'basic' && x.metricId === 'MAP').value, 0);
});

test('supports the older artifact response without inventing case-level data or F1', () => {
  const result = normalizeEvaluationData({ status: 'success', data: { strategies: [{ strategy: 'basic', map: 0, mrr: 0.3, ndcg_at_5: null, cases: 12 }], metadata: { test_cases: 226 } }, timestamp: 'request-time' });
  assert.equal(result.aggregates[0].value, 0);
  assert.equal(result.aggregates.find(row => row.metricId === 'MAP').n, 12);
  assert.equal(result.aggregates.find(row => row.metricId === 'MRR').n, null);
  assert.equal(result.source.datasetSize, null);
  assert.equal(result.source.timestamp, null);
  assert.deepEqual(result.cases, []);
  assert.equal(result.metrics.some(x => x.id.startsWith('F1')), false);
});

test('HTTP and payload failures surface to the page instead of returning samples', async () => {
  await assert.rejects(fetchVisualizationData({ fetchImpl: async () => ({ ok: false, status: 503 }), baseUrl: '/api' }), /503/);
  await assert.rejects(fetchVisualizationData({ fetchImpl: async () => ({ ok: true, json: async () => ({ status: 'error' }) }), baseUrl: '/api' }), /artifact/i);
  let requested;
  await fetchVisualizationData({ fetchImpl: async url => { requested = url; return { ok: true, json: async () => fixture() }; }, baseUrl: '/api/' });
  assert.equal(requested, '/api/evaluation/artifacts');
});

test('a stalled request times out after 30 seconds, aborts fetch and gives retry guidance', async context => {
  context.mock.timers.enable({ apis: ['setTimeout'] });
  let requestSignal;
  const pending = fetchVisualizationData({ fetchImpl: (_, options) => { requestSignal = options.signal; return new Promise(() => {}); }, baseUrl: '/api' });
  const rejection = assert.rejects(pending, error => error.name === 'TimeoutError' && /30 วินาที/.test(error.message) && /ลองโหลดใหม่/.test(error.message));
  context.mock.timers.tick(29_999);
  assert.equal(requestSignal.aborted, false);
  context.mock.timers.tick(1);
  await rejection;
  assert.equal(requestSignal.aborted, true);
  assert.equal(requestSignal.reason.name, 'TimeoutError');
});

test('timeout also bounds a stalled response body and a retry can return real data', async context => {
  context.mock.timers.enable({ apis: ['setTimeout'] });
  const pending = fetchVisualizationData({ fetchImpl: async () => ({ ok: true, json: () => new Promise(() => {}) }), baseUrl: '/api', timeoutMs: 10_000 });
  const rejection = assert.rejects(pending, { name: 'TimeoutError' });
  await Promise.resolve();
  context.mock.timers.tick(10_000);
  await rejection;
  const retry = await fetchVisualizationData({ fetchImpl: async () => ({ ok: true, json: async () => fixture() }), baseUrl: '/api' });
  assert.equal(retry.source.datasetSize, 2);
});

test('caller cancellation retains its reason and is distinct from timeout', async context => {
  context.mock.timers.enable({ apis: ['setTimeout'] });
  const controller = new AbortController();
  const reason = new DOMException('View was unmounted', 'AbortError');
  let requestSignal;
  const pending = fetchVisualizationData({ signal: controller.signal, fetchImpl: (_, options) => { requestSignal = options.signal; return new Promise(() => {}); }, baseUrl: '/api' });
  const rejection = assert.rejects(pending, error => error === reason && error.name === 'AbortError');
  controller.abort(reason);
  await rejection;
  assert.equal(requestSignal.reason, reason);
  context.mock.timers.tick(30_000);
  assert.equal(requestSignal.reason, reason);
  let fetchCalled = false;
  await assert.rejects(fetchVisualizationData({ signal: controller.signal, fetchImpl: () => { fetchCalled = true; }, baseUrl: '/api' }), error => error === reason);
  assert.equal(fetchCalled, false);
});

test('automated corpus qrels expose judgment method and never imply expert validation', () => {
  const payload = fixture();
  payload.data.relevance_provenance = {
    artifact_kind: 'rescored_recorded_rankings',
    judgment_method: 'automated_keyword_matching', judgment_label: 'automated_corpus_qrels_not_human_judgment',
    evaluation_unit: 'chunk', relevant_threshold: 1, num_queries: 101, num_corpus_chunks: 896,
    judgment_scale: { 0: 'not_relevant', 1: 'partially_relevant', 2: 'highly_relevant' },
    qrels_path: 'recorded_qrels.json', qrels_sha256: 'recorded_hash', qrels_actual_sha256: 'current_hash', qrels_hash_match: false,
    source_artifacts: { 'completed_rankings.json': 'rankings_hash' }, source_hash_matches: { 'completed_rankings.json': false }, source_artifacts_hash_match: false,
    strategy_source_mapping: { basic: 'completed_rankings.json' }, denominator_sources: ['corpus_qrels'],
    ground_truth_code_conflicts: [{ case_id: 'CASE_A', code: 'F91', recorded_label: 'NSSI', current_label: 'Conduct disorders', status: 'requires_expert_adjudication_before_current_taxonomy_benchmark' }],
  };
  payload.data.metric_contract = { precision_denominator: 'min(k, returned_document_count)' };
  payload.data.per_strategy.basic[0].metrics.total_relevant_source = 'corpus_qrels';
  const result = normalizeEvaluationData(payload);
  assert.equal(result.source.relevance.method, 'automated_keyword_matching');
  assert.equal(result.source.relevance.evaluationUnit, 'chunk');
  assert.equal(result.source.relevance.numCorpusChunks, 896);
  assert.equal(result.source.relevance.qrelsPath, 'recorded_qrels.json');
  assert.equal(result.source.relevance.hashMatch, false);
  assert.equal(result.source.relevance.qrelsHash, 'recorded_hash');
  assert.equal(result.source.relevance.actualQrelsHash, 'current_hash');
  assert.equal(result.source.relevance.artifactKind, 'rescored_recorded_rankings');
  assert.equal(result.source.relevance.sourceArtifactsHashMatch, false);
  assert.equal(result.source.relevance.sourceHashMatches['completed_rankings.json'], false);
  assert.equal(result.source.relevance.groundTruthCodeConflicts[0].recordedLabel, 'NSSI');
  assert.equal(result.source.metricContract.precisionDenominator, 'min(k, returned_document_count)');
  assert.equal(result.source.relevance.independentHumanReview, null);
  assert.equal(result.source.relevance.strategySourceMapping.basic, 'completed_rankings.json');
  assert.ok(result.warnings.some(x => x.includes('ไม่ใช่คะแนนที่ผู้เชี่ยวชาญตัดสิน')));
  assert.ok(result.warnings.some(x => x.includes('corpus_qrels')));
  assert.ok(result.warnings.some(x => x.includes('hash ของ qrels ไม่ตรง')));
  assert.ok(result.warnings.some(x => x.includes('อันดับค้นคืนต้นทางไม่ตรง')));
  assert.ok(result.warnings.some(x => x.includes('ไม่ใช่การรันค้นคืนใหม่')));
  assert.ok(result.warnings.some(x => x.includes('ข้อขัดแย้งของรหัสอ้างอิง 1 เคส')));
});

test('backend provenance preserves true verification and denominator scope when case rows are absent', () => {
  const payload = fixture();
  payload.data.per_strategy = {};
  payload.data.relevance_provenance = { judgment_method: 'automated_keyword_matching', qrels_hash_match: true, source_artifacts_hash_match: true, independent_human_review: false, denominator_sources: ['corpus_qrels'] };
  const result = normalizeEvaluationData(payload);
  assert.equal(result.source.relevance.hashMatch, true);
  assert.equal(result.source.relevance.sourceArtifactsHashMatch, true);
  assert.equal(result.source.relevance.independentHumanReview, false);
  assert.deepEqual(result.source.denominatorSources, ['corpus_qrels']);
  assert.equal(result.warnings.some(x => x.includes('hash ของ qrels ไม่ตรง')), false);
  assert.equal(result.warnings.some(x => x.includes('ไม่ระบุชุดเอกสารที่ใช้เป็นตัวหาร')), false);
});

test('derived corpus-qrels artifact retains every recorded aggregate without inventing clinical scores', async () => {
  const read = async name => JSON.parse(await readFile(new URL(`../../../evaluation_results/retrieval_qrels_derived_20260912/${name}`, import.meta.url), 'utf8'));
  const summary = await read('retrieval_qrels_summary.json');
  const cases = await read('retrieval_qrels_cases.json');
  const result = normalizeEvaluationData({ status: 'success', data: { aggregates: summary.aggregates, per_strategy: cases.per_strategy, metadata: summary.metadata } });
  for (const row of result.aggregates) assert.equal(row.value, summary.aggregates[row.systemId][row.metricId].mean);
  assert.equal(result.cases.length, 101);
  assert.equal(result.source.relevance.method, 'automated_keyword_matching');
  assert.equal(result.source.relevance.independentHumanReview, null);
  assert.deepEqual(result.source.denominatorSources, ['corpus_qrels']);
  assert.ok(result.metrics.every(metric => metric.unit === 'score' || metric.unit === 'seconds'));
});

test('recorded nDCG@10 pairs reproduce the thesis counts and distinguish why both scores are zero', async () => {
  const path = new URL('../../../evaluation_results/retrieval_qrels_derived_20260912/retrieval_qrels_cases.json', import.meta.url);
  const data = JSON.parse(await readFile(path, 'utf8'));
  const cases = normalizeEvaluationData({ status: 'success', data }).cases;
  const pairs = pairedCaseOutcomes(cases);
  const counts = pairs.map(({ family, outcomes, zeroTies, noPositiveQrels, missedPositiveQrels }) => [
    family, outcomes.better.length, outcomes.same.length, outcomes.worse.length, zeroTies, noPositiveQrels, missedPositiveQrels,
  ]);
  assert.deepEqual(counts, [
    ['BM25', 62, 30, 9, 26, 15, 11],
    ['Dense', 37, 47, 17, 39, 15, 24],
    ['HyDE', 8, 87, 6, 86, 15, 71],
    ['Hybrid', 53, 28, 20, 24, 15, 9],
  ]);
  const example = pairs[1].outcomes.worse.find(row => row.id === 'MENTAL_006');
  assert.deepEqual([example.beforeRank, example.afterRank], [9, 'outside']);

  const row = cases.find(entry => entry.id === example.id);
  const missing = { ...row, values: { ...row.values, 'h2l-naive_rag': { 'nDCG@10': null } } };
  const partial = pairedCaseOutcomes([missing]).find(pair => pair.family === 'Dense');
  assert.equal(partial.total, 0);
  assert.equal(partial.zeroTies, 0);
});

test('real repository artifacts round-trip every recorded aggregate and case score', async () => {
  const read = async name => JSON.parse(await readFile(new URL(`../../../${name}`, import.meta.url), 'utf8'));
  const summary = await read('evaluation_results/proper_eval_latest_summary.json');
  const cases = await read('evaluation_results/proper_eval_latest_cases.json');
  const result = normalizeEvaluationData({ status: 'success', data: { aggregates: summary.aggregates, per_strategy: cases.per_strategy, metadata: summary.metadata } });
  assert.equal(result.source.datasetSize, summary.metadata.num_cases);
  for (const metric of result.metrics) {
    for (const system of result.systems) {
      const expected = summary.aggregates[system.id]?.[metric.id]?.mean ?? null;
      assert.equal(result.aggregates.find(x => x.systemId === system.id && x.metricId === metric.id).value, expected);
    }
  }
  const original = cases.per_strategy.bm25_only[0];
  assert.equal(result.cases.find(x => x.id === original.case_id).values.bm25_only.MAP, original.metrics.MAP);
  assert.ok(getMetricReading('MAP', 0.25).includes('AP'));
});
