/** Derived views of recorded measurements. Missing observations remain missing. */
export const ATLAS_PAIRS = [
  { family: 'BM25', baseline: 'bm25_only', expansion: 'expand-bm25', enhanced: 'h2l-bm25', color: 'var(--ea-cyan)' },
  { family: 'Dense', baseline: 'naive_rag', expansion: 'expand-naive_rag', enhanced: 'h2l-naive_rag', color: 'var(--ea-violet)' },
  { family: 'HyDE', baseline: 'hyde', expansion: 'expand-hyde', enhanced: 'h2l-hyde', color: 'var(--ea-amber)' },
  { family: 'Hybrid', baseline: 'basic', expansion: 'expand-hybrid', enhanced: 'h2l-hybrid', color: 'var(--ea-teal)' },
];

export const isRecorded = (value) => typeof value === 'number' && Number.isFinite(value);

export function atlasSystem(id) {
  const pair = ATLAS_PAIRS.find((entry) => entry.baseline === id || entry.enhanced === id || entry.expansion === id);
  return pair ? {
    name: `${id === pair.enhanced ? 'H2L · ' : id === pair.expansion ? 'QE · ' : ''}${pair.family}`,
    family: pair.family, enhanced: id === pair.enhanced, expanded: id === pair.expansion, color: pair.color,
  } : { name: id, family: id, enhanced: false, expanded: false, color: 'var(--ea-muted)' };
}

export function atlasValue(data, systemId, metricId) {
  const value = data.aggregates.find((row) => row.systemId === systemId && row.metricId === metricId)?.value;
  return isRecorded(value) ? value : null;
}

export function atlasMetrics(data, selectedMetricId) {
  const available = data.metrics.filter((metric) => metric.bounded);
  const cutoff = selectedMetricId?.split('@')[1] || String(data.source?.topK || '10');
  const chosen = ['MAP', 'MRR', `nDCG@${cutoff}`, `P@${cutoff}`, `R@${cutoff}`, `F1@${cutoff}`];
  return chosen.map((id) => available.find((metric) => metric.id === id)).filter(Boolean);
}

export function pairedChanges(data, metricId) {
  return ATLAS_PAIRS.map((pair) => {
    const baseline = atlasValue(data, pair.baseline, metricId);
    const enhanced = atlasValue(data, pair.enhanced, metricId);
    return { ...pair, before: baseline, after: enhanced, delta: baseline === null || enhanced === null ? null : enhanced - baseline };
  }).filter((row) => row.before !== null || row.after !== null);
}

/** Points on the quality/latency frontier: lower x and higher y are preferred. */
export function paretoPoints(points) {
  const valid = points.filter((point) => isRecorded(point.x) && point.x >= 0 && isRecorded(point.y));
  return valid.filter((point) => !valid.some((other) => other.x <= point.x && other.y >= point.y && (other.x < point.x || other.y > point.y)))
    .sort((a, b) => a.x - b.x || b.y - a.y);
}

function quantile(sorted, probability) {
  if (!sorted.length) return null;
  const index = (sorted.length - 1) * probability;
  const lower = Math.floor(index);
  return sorted[lower] + (sorted[Math.ceil(index)] - sorted[lower]) * (index - lower);
}

export function distributionSummary(values) {
  const sorted = values.filter(isRecorded).slice().sort((a, b) => a - b);
  return { n: sorted.length, values: sorted, min: sorted[0] ?? null, max: sorted.at(-1) ?? null,
    q1: quantile(sorted, 0.25), median: quantile(sorted, 0.5), q3: quantile(sorted, 0.75) };
}

/** Gaussian KDE is a shape estimate, never a confidence interval. */
export function distributionDensity(summary) {
  if (summary.n < 2) return [];
  const mean = summary.values.reduce((sum, value) => sum + value, 0) / summary.n;
  const sd = Math.sqrt(summary.values.reduce((sum, value) => sum + (value - mean) ** 2, 0) / (summary.n - 1));
  const bandwidth = Math.max(0.025, 1.06 * sd * summary.n ** -0.2);
  return Array.from({ length: 81 }, (_, index) => {
    const x = index / 80;
    const density = summary.values.reduce((sum, value) => sum + Math.exp(-0.5 * ((x - value) / bandwidth) ** 2), 0) / (summary.n * bandwidth * Math.sqrt(2 * Math.PI));
    return { x, density };
  });
}
