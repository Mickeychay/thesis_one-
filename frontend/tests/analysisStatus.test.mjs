import test from 'node:test';
import assert from 'node:assert/strict';
import { isDegradedAnalysis } from '../src/utils/analysisStatus.js';
test('a ready runtime does not hide a degraded case result', () => assert.equal(isDegradedAnalysis({ status: 'degraded', runtime_status: { status: 'ready' } }), true));
test('fallback, incomplete L2, and retrieval errors remain visible independently', () => {
  for (const result of [{ strategy_fallback: true }, { detection_info: { l2_degraded: true } }, { retrieval_trace: { errors: ['reranker unavailable'] } }]) assert.equal(isDegradedAnalysis(result), true);
});
test('missing and nominal results do not invent case degradation', () => {
  for (const result of [null, { status: 'ok', detection_info: { l2_degraded: false }, retrieval_trace: { errors: [] } }]) assert.equal(isDegradedAnalysis(result), false);
});
