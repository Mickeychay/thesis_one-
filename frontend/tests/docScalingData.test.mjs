import test from 'node:test';
import assert from 'node:assert/strict';
import { getDocScalingPoint } from '../src/utils/docScalingData.js';

const makeRun = (topK, baseMetrics, h2lMetrics, source = 'detected') => ({
  problem_source: source,
  top_k: topK,
  rows: [
    { strategy: 'basic', ...baseMetrics },
    { strategy: 'h2l-hybrid', ...h2lMetrics },
  ],
});

test('cutoff metrics use the exact K without substituting @5 or @10', () => {
  for (const metric of ['nDCG', 'P', 'R', 'F1']) {
    for (const k of [1, 3, 5, 10, 15]) {
      const run = makeRun(k,
        { [`${metric}@${k}`]: 0.2, [`${metric}@${k === 5 ? 10 : 5}`]: 0.8 },
        { [`${metric}@${k}`]: 0.3, [`${metric}@${k === 5 ? 10 : 5}`]: 0.9 });
      const point = getDocScalingPoint([run], 'detected', metric, k);
      assert.equal(point.base, 0.2);
      assert.equal(point.h2l, 0.3);
      assert.equal(point.unavailable, false);
    }
  }
});

test('a different cutoff cannot fill a missing metric at the requested K', () => {
  const run = makeRun(15, { 'nDCG@10': 0.229 }, { 'nDCG@10': 0.323 });
  assert.deepEqual(getDocScalingPoint([run], 'detected', 'nDCG', 15), {
    topK: 15, h2l: null, base: null, delta: null, pct: null, unavailable: true,
  });
});

test('missing runs, rows, nulls, and nonnumeric values never become zero', () => {
  for (const runs of [undefined, [], [makeRun(5, {}, {})],
    [makeRun(5, { 'P@5': null }, { 'P@5': null })],
    [makeRun(5, { 'P@5': '' }, { 'P@5': '0.4' })],
    [makeRun(5, { 'P@5': NaN }, { 'P@5': Infinity })],
    [{ problem_source: 'detected', top_k: 5, rows: [] }]]) {
    assert.deepEqual(getDocScalingPoint(runs, 'detected', 'P', 5), {
      topK: 5, h2l: null, base: null, delta: null, pct: null, unavailable: true,
    });
  }
});

test('a single recorded side remains readable while comparisons stay missing', () => {
  const run = makeRun(3, { 'R@3': null }, { 'R@3': 0.4 });
  assert.deepEqual(getDocScalingPoint([run], 'detected', 'R', 3), {
    topK: 3, h2l: 0.4, base: null, delta: null, pct: null, unavailable: true,
  });
});

test('recorded zeros are valid values, with no percentage gain for a zero baseline', () => {
  for (const h2l of [0, 0.25]) {
    const run = makeRun(5, { 'F1@5': 0 }, { 'F1@5': h2l });
    assert.deepEqual(getDocScalingPoint([run], 'detected', 'F1', 5), {
      topK: 5, h2l, base: 0, delta: h2l, pct: null, unavailable: false,
    });
  }
});

test('negative differences and percentage changes keep their signs', () => {
  const run = makeRun(10, { 'nDCG@10': 0.5 }, { 'nDCG@10': 0.25 });
  assert.deepEqual(getDocScalingPoint([run], 'detected', 'nDCG', 10), {
    topK: 10, h2l: 0.25, base: 0.5, delta: -0.25, pct: -50, unavailable: false,
  });
});

test('MAP and MRR use the source and exact run size without a cutoff suffix', () => {
  const runs = [
    makeRun(5, { MAP: 0.8, MRR: 0.9 }, { MAP: 0.9, MRR: 1 }),
    makeRun(15, { MAP: 0.1, MRR: 0.2 }, { MAP: 0.3, MRR: 0.4 }),
    makeRun(15, { MAP: 0.5, MRR: 0.6 }, { MAP: 0.7, MRR: 0.8 }, 'gold'),
  ];
  assert.equal(getDocScalingPoint(runs, 'detected', 'MAP', 15).base, 0.1);
  assert.equal(getDocScalingPoint(runs, 'detected', 'MAP', 15).h2l, 0.3);
  assert.equal(getDocScalingPoint(runs, 'gold', 'MRR', 15).base, 0.6);
  assert.equal(getDocScalingPoint(runs, 'gold', 'MRR', 15).h2l, 0.8);
  assert.equal(getDocScalingPoint(runs, 'gold', 'MAP', 5).unavailable, true);
});
