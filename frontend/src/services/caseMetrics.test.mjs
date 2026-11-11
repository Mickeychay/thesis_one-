import assert from 'node:assert/strict';
import test from 'node:test';
import { caseOperationalProfile, caseComparisonRows } from './caseMetrics.js';

test('missing ground-truth measurements do not turn into zero', () => {
  const result = caseOperationalProfile({ ground_truth_metrics_available: true, p_at_5: null, r_at_5: 0, ndcg_at_5: '', f1_at_5: undefined }, 5, 5);
  assert.deepEqual(result.items.map(item => item.label), ['R@5']);
  assert.equal(result.items[0].value, 0);
});

test('unavailable counts and scores remain absent and operational counts are not recall', () => {
  const empty = caseOperationalProfile({}, null, null);
  assert.equal(empty.requestedTopK, null);
  assert.equal(empty.returned, null);
  assert.deepEqual(empty.items, []);
  const result = caseOperationalProfile({ avg_confidence: 0, accepted_ratio: null }, 15, 15);
  assert.equal(result.items[0].label, 'เอกสารที่คืน / ที่ร้องขอ');
  assert.equal(result.items[0].displayValue, '15/15');
  assert.equal(result.items[1].value, 0);
  assert.ok(result.items[1].meaning.includes('ไม่ใช่ความน่าจะเป็น'));
});

test('comparison keeps raw negative scores, missing values, actual zero and milliseconds honest', () => {
  const rows = caseComparisonRows({ rows: [
    { strategy: 'basic', retrieval_time_ms: 0, avg_retrieval_score: -0.2, avg_confidence: null, quality_relative: 1 },
    { strategy: 'h2l-hybrid', retrieval_time_s: 1.25, avg_retrieval_score: 0, avg_confidence: 0 },
    { strategy: 'failed', errors: ['runtime failed'], retrieval_time_ms: 100 },
    { strategy: 'missing', retrieval_time: null, avg_retrieval_score: null },
  ] });
  assert.equal(rows.length, 3);
  assert.equal(rows[0].retrievalTimeMs, 0);
  assert.equal(rows[0].rawScore, -0.2);
  assert.equal(rows[0].confidence, null);
  assert.equal(rows[1].retrievalTimeMs, 1250);
  assert.equal(rows[1].rawScore, 0);
  assert.equal(rows[1].confidence, 0);
  assert.equal(rows[2].retrievalTimeMs, null);
  assert.equal(rows[2].rawScore, null);
  assert.equal(Object.hasOwn(rows[0], 'quality'), false);
});
