/**
 * Pure presentation, filtering, sorting, and non-overlapping label helpers for
 * the Metric Explorer (BenchmarkView). Keeps raw system IDs intact while
 * providing role metadata, Pareto frontier overlays, and case deltas.
 */
import { ATLAS_PAIRS, isRecorded, paretoPoints } from './evidenceAtlasData.js';

export function systemRoleMeta(id) {
  const pair = ATLAS_PAIRS.find((entry) => entry.baseline === id || entry.expansion === id || entry.enhanced === id);
  if (!pair) {
    return { family: null, tier: 'other', tierLabel: 'ระบบทดสอบ', shortName: id };
  }
  if (id === pair.enhanced) {
    return { family: pair.family, tier: 'h2l', tierLabel: `H2L · ${pair.family}`, shortName: `H2L · ${pair.family}` };
  }
  if (id === pair.expansion) {
    return { family: pair.family, tier: 'expansion', tierLabel: `QE · ${pair.family}`, shortName: `QE · ${pair.family}` };
  }
  return { family: pair.family, tier: 'baseline', tierLabel: `Baseline · ${pair.family}`, shortName: pair.family };
}

export function radarMetricsForCutoff(metrics, selectedMetric) {
  if (!Array.isArray(metrics) || !selectedMetric) return [];
  const metricGroups = ['MAP', 'MRR', 'nDCG@', 'P@', 'R@', 'F1@'];
  const selectedCutoff = selectedMetric.id.split('@')[1];
  return metricGroups.map((prefix) => {
    const family = metrics.filter((metric) => metric.bounded && (metric.id === prefix || metric.id.startsWith(prefix)));
    return family.find((metric) => metric.id === selectedMetric.id)
      || family.find((metric) => selectedCutoff && metric.id === `${prefix}${selectedCutoff}`)
      || family.slice().sort((a, b) => (Number(b.id.split('@')[1]) || 0) - (Number(a.id.split('@')[1]) || 0))[0];
  }).filter(Boolean);
}

/** Suggests a clean zoomed ceiling when all radar values sit well below 1. */
export function radarSuggestedCeiling(rows, selectedSystems, percent = false) {
  if (!Array.isArray(rows) || !rows.length) return percent ? 100 : 1;
  const maxVal = rows.reduce((best, row) => {
    for (const id of selectedSystems) {
      if (isRecorded(row[id]) && row[id] > best) best = row[id];
    }
    return best;
  }, 0);
  if (maxVal <= 0) return percent ? 100 : 1;
  const steps = percent ? [25, 40, 50, 60, 75, 100] : [0.25, 0.4, 0.5, 0.6, 0.75, 1];
  const target = maxVal * 1.15;
  return steps.find((step) => step >= target) ?? (percent ? 100 : 1);
}

export function computeHeatmapRows(cases, selectedSystems, metricId, { filter = 'all', sort = 'default' } = {}) {
  const [primaryId, baselineId] = selectedSystems;
  const enriched = (Array.isArray(cases) ? cases : []).map((row, index) => {
    const primary = primaryId ? row.values?.[primaryId]?.[metricId] : null;
    const secondary = baselineId && baselineId !== primaryId ? row.values?.[baselineId]?.[metricId] : null;
    const delta = isRecorded(primary) && isRecorded(secondary) ? primary - secondary : null;
    const direction = delta === null ? 'missing' : delta > 1e-9 ? 'improved' : delta < -1e-9 ? 'worsened' : 'same';
    return {
      id: row.id,
      index,
      row,
      primary: isRecorded(primary) ? primary : null,
      secondary: isRecorded(secondary) ? secondary : null,
      delta,
      direction,
    };
  });

  const counts = {
    all: enriched.length,
    improved: enriched.filter((item) => item.direction === 'improved').length,
    same: enriched.filter((item) => item.direction === 'same').length,
    worsened: enriched.filter((item) => item.direction === 'worsened').length,
  };

  const filtered = filter === 'all' ? enriched : enriched.filter((item) => item.direction === filter);
  const sorted = filtered.slice();
  if (sort === 'deltaDesc') {
    sorted.sort((a, b) => (b.delta ?? -Infinity) - (a.delta ?? -Infinity) || a.index - b.index);
  } else if (sort === 'deltaAsc') {
    sorted.sort((a, b) => (a.delta ?? Infinity) - (b.delta ?? Infinity) || a.index - b.index);
  } else if (sort === 'scoreDesc') {
    sorted.sort((a, b) => (b.primary ?? -Infinity) - (a.primary ?? -Infinity) || a.index - b.index);
  }
  return { rows: sorted, counts };
}

/** Computes Pareto frontier and non-overlapping label tags for Tradeoff scatter points. */
export function computeTradeoffLayout(points, { selectedId, baselineId } = {}) {
  const valid = (Array.isArray(points) ? points : []).filter((p) => isRecorded(p.x) && isRecorded(p.y));
  if (!valid.length) return { points: [], frontier: [], maxX: 1, maxY: 1 };

  const frontier = paretoPoints(valid);
  const frontierIds = new Set(frontier.map((p) => p.id));
  const maxX = Math.max(...valid.map((p) => p.x), 0.1);
  const maxY = Math.max(...valid.map((p) => p.y), 0.1);

  const priority = (point) => {
    if (point.id === selectedId) return 0;
    if (point.id === baselineId) return 1;
    if (frontierIds.has(point.id)) return 2;
    return 3;
  };

  const placed = [];
  const xSpan = Math.max(maxX, 0.5);
  const ySpan = Math.max(maxY, 0.25);

  const ordered = valid.slice().sort((a, b) => priority(a) - priority(b) || b.y - a.y);
  const labelsById = new Map();

  for (const point of ordered) {
    const isPriority = priority(point) <= 2;
    if (!isPriority) {
      labelsById.set(point.id, null);
      continue;
    }
    const tooClose = placed.some((other) => {
      const dx = Math.abs(other.x - point.x) / xSpan;
      if (dx >= 0.22) return false;
      // Labels sit above points (`position="top"`), so check extra headroom below higher points.
      return other.y >= point.y
        ? (other.y - point.y) / ySpan < 0.36
        : (point.y - other.y) / ySpan < 0.2;
    });
    if (tooClose && point.id !== selectedId) {
      labelsById.set(point.id, null);
      continue;
    }
    placed.push(point);
    labelsById.set(point.id, systemRoleMeta(point.id).shortName);
  }

  return {
    points: valid.map((point) => ({
      ...point,
      role: systemRoleMeta(point.id),
      isFrontier: frontierIds.has(point.id),
      directLabel: labelsById.get(point.id) ?? '',
    })),
    frontier,
    maxX,
    maxY,
  };
}
