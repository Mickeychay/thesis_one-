import assert from 'node:assert/strict';
import test from 'node:test';
import { pairMetricValue, recordedNumber } from '../src/utils/recordedMetrics.js';

test('a metric is read at its exact cutoff without substituting a different evaluation', () => {
  const pair = { base_ndcg_at_5: 0.74, h2l_ndcg_at_5: 0.82, base_p_at_10: 0.8 };
  assert.equal(pairMetricValue(pair, 'base', 'nDCG@5'), 0.74);
  assert.equal(pairMetricValue(pair, 'h2l', 'nDCG@5'), 0.82);
  for (const metric of ['nDCG@1', 'nDCG@3', 'nDCG@10', 'nDCG@15', 'P@15']) {
    assert.equal(pairMetricValue(pair, 'base', metric), null);
  }
});

test('unknown values never become observed zeroes', () => {
  for (const value of [null, undefined, '', '0', false, NaN, Infinity]) {
    assert.equal(recordedNumber(value), null);
  }
  assert.equal(recordedNumber(0), 0);
  assert.equal(pairMetricValue({ h2l_mrr: 0 }, 'h2l', 'MRR'), 0);
  assert.equal(pairMetricValue({ base_quality: 0.6 }, 'base', 'MAP'), 0.6);
});
