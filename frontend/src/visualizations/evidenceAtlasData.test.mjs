import assert from 'node:assert/strict';
import test from 'node:test';
import { atlasMetrics, atlasValue, distributionDensity, distributionSummary, pairedChanges, paretoPoints } from './evidenceAtlasData.js';

test('a missing paired measurement remains missing, while a recorded zero is preserved', () => {
  const data = { aggregates: [{ systemId: 'basic', metricId: 'MAP', value: 0 }, { systemId: 'h2l-hybrid', metricId: 'MAP', value: null }] };
  assert.equal(atlasValue(data, 'basic', 'MAP'), 0);
  assert.equal(atlasValue(data, 'h2l-hybrid', 'MAP'), null);
  assert.equal(pairedChanges(data, 'MAP')[0].delta, null);
});

test('parallel dimensions use the requested cutoff and never silently substitute another Top-K', () => {
  const data = { source: { topK: 15 }, metrics: ['MAP', 'MRR', 'nDCG@5', 'nDCG@15', 'P@5', 'R@15'].map((id) => ({ id, bounded: true })) };
  assert.deepEqual(atlasMetrics(data, 'nDCG@15').map((metric) => metric.id), ['MAP', 'MRR', 'nDCG@15', 'R@15']);
});

test('Pareto frontier retains equal optimal measurements and rejects slower lower-quality systems', () => {
  const points = [{ id: 'a', x: 1, y: 0.4 }, { id: 'b', x: 2, y: 0.8 }, { id: 'c', x: 3, y: 0.7 }, { id: 'd', x: 2, y: 0.8 }, { id: 'missing', x: null, y: 1 }];
  assert.deepEqual(paretoPoints(points).map((point) => point.id), ['a', 'b', 'd']);
});

test('distribution quartiles are computed from observed cases and do not create synthetic observations', () => {
  const summary = distributionSummary([0, 0.25, 0.5, 0.75, 1, null, undefined, NaN]);
  assert.deepEqual([summary.n, summary.min, summary.q1, summary.median, summary.q3, summary.max], [5, 0, 0.25, 0.5, 0.75, 1]);
  assert.equal(distributionSummary([]).median, null);
  assert.deepEqual(distributionDensity(distributionSummary([0.3])), []);
  assert.ok(distributionDensity(summary).every((point) => Number.isFinite(point.density) && point.density >= 0));
});
