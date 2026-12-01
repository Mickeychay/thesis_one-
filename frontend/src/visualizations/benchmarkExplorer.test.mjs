import test from 'node:test';
import assert from 'node:assert/strict';
import {
  systemRoleMeta, radarMetricsForCutoff, radarSuggestedCeiling,
  computeHeatmapRows, computeTradeoffLayout,
} from './benchmarkExplorer.js';

test('systemRoleMeta classifies baseline, expansion, H2L, and unknown systems honestly', () => {
  assert.equal(systemRoleMeta('h2l-hybrid').tier, 'h2l');
  assert.equal(systemRoleMeta('expand-bm25').tier, 'expansion');
  assert.equal(systemRoleMeta('basic').tier, 'baseline');
  assert.equal(systemRoleMeta('custom-x').tier, 'other');
  assert.equal(systemRoleMeta('custom-x').shortName, 'custom-x');
});

test('radarMetricsForCutoff preserves the selected cutoff without mixing cutoffs', () => {
  const metrics = ['MAP', 'MRR', 'nDCG@5', 'nDCG@10', 'P@5', 'R@5', 'F1@5'].map((id) => ({ id, bounded: true }));
  assert.deepEqual(
    radarMetricsForCutoff(metrics, { id: 'nDCG@5' }).map((m) => m.id),
    ['MAP', 'MRR', 'nDCG@5', 'P@5', 'R@5', 'F1@5'],
  );
});

test('radarSuggestedCeiling finds compact ceiling for small recorded scores', () => {
  const rows = [{ a: 0.4951, b: 0.3836 }, { a: 0.3232, b: 0.2291 }];
  assert.equal(radarSuggestedCeiling(rows, ['a', 'b'], false), 0.6);
  assert.equal(radarSuggestedCeiling(rows.map((r) => ({ a: r.a * 100, b: r.b * 100 })), ['a', 'b'], true), 60);
  assert.equal(radarSuggestedCeiling([{ a: null }], ['a'], false), 1);
});

test('computeHeatmapRows preserves missing values and counts case outcomes accurately', () => {
  const cases = [
    { id: 'c1', values: { h2l: { m: 0.5 }, base: { m: 0.2 } } },
    { id: 'c2', values: { h2l: { m: 0.1 }, base: { m: 0.3 } } },
    { id: 'c3', values: { h2l: { m: 0 }, base: { m: 0 } } },
    { id: 'c4', values: { h2l: { m: null }, base: { m: 0.4 } } },
  ];
  const all = computeHeatmapRows(cases, ['h2l', 'base'], 'm');
  assert.deepEqual(all.counts, { all: 4, improved: 1, same: 1, worsened: 1 });
  assert.equal(all.rows[3].delta, null);
  assert.equal(all.rows[2].delta, 0);

  const improved = computeHeatmapRows(cases, ['h2l', 'base'], 'm', { filter: 'improved' });
  assert.deepEqual(improved.rows.map((r) => r.id), ['c1']);

  const sorted = computeHeatmapRows(cases, ['h2l', 'base'], 'm', { sort: 'deltaDesc' });
  assert.deepEqual(sorted.rows.map((r) => r.id), ['c1', 'c3', 'c2', 'c4']);
});

test('computeTradeoffLayout marks Pareto frontier and skips overlapping labels in clusters', () => {
  const points = [
    { id: 'h2l-bm25', x: 0.004, y: 0.3176 },
    { id: 'bm25_only', x: 0.003, y: 0.1603 },
    { id: 'expand-bm25', x: 0.0043, y: 0.2709 },
    { id: 'h2l-hybrid', x: 20.46, y: 0.3232 },
    { id: 'basic', x: 20.25, y: 0.2291 },
  ];
  const layout = computeTradeoffLayout(points, { selectedId: 'h2l-hybrid', baselineId: 'basic' });
  assert.deepEqual(layout.frontier.map((p) => p.id), ['bm25_only', 'h2l-bm25', 'h2l-hybrid']);
  const selected = layout.points.find((p) => p.id === 'h2l-hybrid');
  assert.ok(selected.directLabel.length > 0);
  const nonFrontier = layout.points.find((p) => p.id === 'expand-bm25');
  assert.equal(nonFrontier.directLabel, '');
  const crowdedBaseline = layout.points.find((p) => p.id === 'basic');
  assert.equal(crowdedBaseline.directLabel, '');
});
