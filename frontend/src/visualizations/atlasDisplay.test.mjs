/** Tests for atlasDisplay helpers (display values come from recorded data only). */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  formatScore, formatSigned, formatPct, metricStats, familyDelta, improvingFamilies,
  kpiCards, distributionMean, deltaForSystem, frontierLabelLayout,
} from './atlasDisplay.js';

const data = {
  systems: [
    { id: 'bm25_only', name: 'BM25' },
    { id: 'h2l-bm25', name: 'H2L · BM25' },
    { id: 'naive_rag', name: 'Dense' },
    { id: 'h2l-naive_rag', name: 'H2L · Dense' },
    { id: 'basic', name: 'Hybrid' },
    { id: 'h2l-hybrid', name: 'H2L · Hybrid' },
  ],
  metrics: [
    { id: 'relevance', label: 'Relevance' },
    { id: 'latency', label: 'Latency' },
  ],
  aggregates: [
    { systemId: 'bm25_only', metricId: 'relevance', value: 0.6, n: 10, min: 0.5, max: 0.7 },
    { systemId: 'h2l-bm25', metricId: 'relevance', value: 0.9, n: 10, min: 0.8, max: 1.0 },
    { systemId: 'naive_rag', metricId: 'relevance', value: 0.84, n: 10, min: 0.7, max: 0.9 },
    { systemId: 'h2l-naive_rag', metricId: 'relevance', value: 0.75, n: 10, min: 0.6, max: 0.85 },
    { systemId: 'basic', metricId: 'relevance', value: 0.55, n: 10, min: 0.4, max: 0.7 },
    { systemId: 'h2l-hybrid', metricId: 'relevance', value: 0.8, n: 10, min: 0.7, max: 0.9 },
    { systemId: 'bm25_only', metricId: 'latency', value: 0, n: 10, min: 0, max: 0 },
  ],
  cases: [],
  source: { datasetSize: 100 },
  warnings: [],
};

test('formatScore keeps missing values as an em dash', () => {
  assert.equal(formatScore(0.9012), '0.9012');
  assert.equal(formatScore(null), '—');
  assert.equal(formatScore(undefined), '—');
});

test('formatSigned marks direction without inventing values', () => {
  assert.equal(formatSigned(0.09), '+0.0900');
  assert.equal(formatSigned(-0.01), '-0.0100');
  assert.equal(formatSigned(null), '—');
});

test('formatPct refuses a zero or missing baseline', () => {
  assert.equal(formatPct({ deltaPct: 40.8333 }), 'เพิ่มขึ้น 40.8%');
  assert.equal(formatPct({ deltaPct: null }), null);
  assert.equal(formatPct(null), null);
});

test('metricStats aggregates recorded values only', () => {
  const stats = metricStats(data, 'relevance');
  assert.equal(stats.n, 6);
  assert.equal(stats.min, 0.55);
  assert.equal(stats.max, 0.9);
  assert.equal(stats.bestSystemId, 'h2l-bm25');
  assert.equal(stats.worstSystemId, 'basic');
  assert.ok(Math.abs(stats.mean - 0.74) < 1e-12);
  assert.equal(metricStats(data, 'unknown').n, 0);
  assert.equal(metricStats(data, 'unknown').mean, null);
});

test('familyDelta reports unknown when either side is missing', () => {
  const readings = familyDelta(data, 'relevance');
  assert.equal(readings.length, 4);
  assert.ok(Math.abs(readings[0].delta - 0.3) < 1e-12);
  assert.ok(Math.abs(readings[0].deltaPct - 50) < 1e-9);
  assert.equal(readings[0].direction, 'up');
  assert.ok(Math.abs(readings[1].delta - (-0.09)) < 1e-12);
  assert.equal(readings[1].direction, 'down');
  assert.equal(readings[2].direction, 'unknown');
  assert.equal(readings[2].delta, null);
  assert.equal(readings[2].deltaPct, null);
  assert.equal(readings[3].direction, 'up');
  const unknown = familyDelta(data, 'missing');
  assert.equal(unknown[0].direction, 'unknown');
  assert.equal(unknown[0].delta, null);
  assert.equal(unknown[0].deltaPct, null);
});

test('familyDelta treats a zero baseline without inventing a percentage', () => {
  const zeroBaseline = familyDelta({ ...data, aggregates: [...data.aggregates, { systemId: 'h2l-bm25', metricId: 'latency', value: 0.5, n: 10 }] }, 'latency');
  assert.equal(zeroBaseline[0].delta, 0.5);
  assert.equal(zeroBaseline[0].deltaPct, null);
});

test('improvingFamilies counts only comparable pairs', () => {
  assert.deepEqual(improvingFamilies(data, 'relevance'), { improved: 2, total: 3 });
  assert.deepEqual(improvingFamilies(data, 'missing'), { improved: 0, total: 0 });
});

test('kpiCards expose recorded counts only', () => {
  const cards = kpiCards(data, data.metrics, 'relevance');
  assert.deepEqual(cards.map((card) => [card.id, card.value]), [
    ['systems', 6], ['samples', 100], ['dimensions', 2], ['improving', 2],
  ]);
  const empty = kpiCards({ ...data, aggregates: [] }, data.metrics, 'relevance');
  assert.equal(empty[2].value, 2);
  assert.equal(empty[3].value, null);
  assert.equal(kpiCards({ ...data, source: {} }, data.metrics, 'relevance')[1].value, null);
});

test('distributionMean averages recorded observations only and returns null when empty', () => {
  assert.equal(distributionMean([]), null);
  assert.equal(distributionMean([null, undefined, NaN]), null);
  assert.equal(distributionMean([0, 0, null]), 0);
  assert.ok(Math.abs(distributionMean([0.1, 0.2, 0.3, null]) - 0.2) < 1e-12);
});

test('deltaForSystem returns signed delta against family baseline for QE and H2L', () => {
  const withExpansion = {
    ...data,
    aggregates: [
      ...data.aggregates,
      { systemId: 'expand-bm25', metricId: 'relevance', value: 0.72, n: 10 },
    ],
  };
  assert.equal(deltaForSystem(withExpansion, 'bm25_only', 'relevance'), null);
  assert.ok(Math.abs(deltaForSystem(withExpansion, 'expand-bm25', 'relevance') - 0.12) < 1e-12);
  assert.ok(Math.abs(deltaForSystem(withExpansion, 'h2l-bm25', 'relevance') - 0.3) < 1e-12);
  assert.ok(Math.abs(deltaForSystem(withExpansion, 'h2l-naive_rag', 'relevance') - (-0.09)) < 1e-12);
  assert.ok(Math.abs(deltaForSystem(withExpansion, 'h2l-hybrid', 'relevance') - 0.25) < 1e-12);
  assert.equal(deltaForSystem(withExpansion, 'h2l-hyde', 'relevance'), null);
});

test('frontierLabelLayout resolves clustered overlaps without hiding active selection', () => {
  const cluster = [
    { id: 'bm25_only', x: 0.01, y: 0.16, labelText: 'BM25 · 0.160 / 0.01 s' },
    { id: 'h2l-bm25', x: 0.02, y: 0.318, labelText: 'H2L · BM25 · 0.318 / 0.02 s' },
    { id: 'naive_rag', x: 0.03, y: 0.143, labelText: 'Dense · 0.143 / 0.03 s' },
    { id: 'h2l-naive_rag', x: 0.04, y: 0.167, labelText: 'H2L · Dense · 0.167 / 0.04 s' },
    { id: 'h2l-hybrid', x: 20.5, y: 0.323, labelText: 'H2L · Hybrid · 0.323 / 20.50 s' },
    { id: 'expand-hybrid', x: 20.1, y: 0.322, labelText: 'QE · Hybrid · 0.322 / 20.10 s' },
  ];
  const layout = frontierLabelLayout(cluster, {
    selected: 'h2l-hybrid',
    bestId: 'h2l-hybrid',
    maxTime: 22.9,
    frontierIds: new Set(['h2l-bm25', 'h2l-hybrid']),
  });
  const active = layout.find((item) => item.id === 'h2l-hybrid');
  assert.equal(active.showActiveCallout, true);
  assert.equal(active.showBestBadge, true);
  // Every placed value label must stay inside the chart bounds (x0=105, y1=385)
  for (const item of layout) {
    if (item.showValue) {
      assert.ok(item.valuePos.x >= 105, `label x ${item.valuePos.x} must stay right of Y-axis`);
      assert.ok(item.valuePos.y <= 381, `label y ${item.valuePos.y} must stay above X-axis`);
    }
  }
  // Clustered dense points suppress collisions rather than stacking identically
  const clusteredValues = layout.filter((item) => ['bm25_only', 'naive_rag', 'h2l-naive_rag'].includes(item.id) && item.showValue);
  assert.ok(clusteredValues.length < 3, 'dense cluster suppresses overlapping labels');
});