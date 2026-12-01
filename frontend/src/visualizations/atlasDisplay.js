/**
 * Pure formatting/aggregation helpers for the Evidence Atlas.
 * Every number comes from recorded data only: missing stays null/'—' and
 * percentages are never derived from a zero or unrecorded baseline.
 */
import { ATLAS_PAIRS, atlasValue, isRecorded } from './evidenceAtlasData.js';

export function formatScore(value, digits = 4) {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—';
  return value.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function formatSigned(value, digits = 4) {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—';
  return `${value > 0 ? '+' : ''}${value.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
}

/** 'เพิ่มขึ้น 40.8%' / 'ลดลง 12.3%' — null when the baseline is 0 or missing. */
export function formatPct(deltaReading) {
  if (!deltaReading || deltaReading.deltaPct === null) return null;
  const prefix = deltaReading.deltaPct > 0 ? 'เพิ่มขึ้น' : deltaReading.deltaPct < 0 ? 'ลดลง' : 'คงที่';
  return `${prefix} ${Math.abs(deltaReading.deltaPct).toLocaleString('en-US', { maximumFractionDigits: 1, minimumFractionDigits: 1 })}%`;
}

export function metricStats(data, metricId) {
  const rows = data.aggregates
    .filter((entry) => entry.metricId === metricId && isRecorded(entry.value))
    .sort((a, b) => a.value - b.value);
  if (!rows.length) return { metricId, n: 0, values: [], min: null, max: null, mean: null, bestSystemId: null, bestValue: null, worstSystemId: null, worstValue: null };
  const values = rows.map((entry) => entry.value);
  const sum = values.reduce((total, value) => total + value, 0);
  return {
    metricId,
    n: values.length,
    values,
    min: values[0],
    max: values.at(-1),
    mean: sum / values.length,
    bestSystemId: rows.at(-1).systemId,
    bestValue: rows.at(-1).value,
    worstSystemId: rows[0].systemId,
    worstValue: rows[0].value,
  };
}

export function familyDelta(data, metricId) {
  return ATLAS_PAIRS.map((pair) => {
    const before = atlasValue(data, pair.baseline, metricId);
    const after = atlasValue(data, pair.enhanced, metricId);
    if (!isRecorded(before) || !isRecorded(after)) {
      return { pair, before: isRecorded(before) ? before : null, after: isRecorded(after) ? after : null, delta: null, deltaPct: null, direction: 'unknown' };
    }
    const delta = after - before;
    return {
      pair,
      before,
      after,
      delta,
      deltaPct: before === 0 ? null : (delta / before) * 100,
      direction: delta > 0 ? 'up' : delta < 0 ? 'down' : 'flat',
    };
  });
}

export function improvingFamilies(data, metricId) {
  const readings = familyDelta(data, metricId);
  return {
    improved: readings.filter((reading) => reading.direction === 'up').length,
    total: readings.filter((reading) => reading.direction !== 'unknown').length,
  };
}

export function kpiCards(data, metrics, metricId) {
  const improving = improvingFamilies(data, metricId);
  return [
    { id: 'systems', label: 'ระบบ', value: Array.isArray(data.systems) ? data.systems.length : null, format: 'int', caption: 'baseline และ enhanced', icon: 'deployed_code' },
    { id: 'samples', label: 'ตัวอย่าง', value: Number.isFinite(data.source?.datasetSize) ? data.source.datasetSize : null, format: 'int', caption: 'เคสที่บันทึกจริง', icon: 'dataset' },
    { id: 'dimensions', label: 'มิติคุณภาพ', value: Array.isArray(metrics) && metrics.length ? metrics.length : null, format: 'int', caption: 'ที่ใช้วาดภาพรวม', icon: 'sensors' },
    { id: 'improving', label: 'กลุ่มที่ดีขึ้น', value: improving.total ? improving.improved : null, format: 'int', caption: `จาก ${improving.total} กลุ่มเปรียบเทียบ`, icon: 'trending_up' },
  ];
}

export function distributionMean(values) {
  const recorded = Array.isArray(values) ? values.filter(isRecorded) : [];
  if (!recorded.length) return null;
  return recorded.reduce((total, value) => total + value, 0) / recorded.length;
}

/** Signed delta relative to the matching family baseline (for QE and H2L variants). */
export function deltaForSystem(data, systemId, metricId) {
  const pair = ATLAS_PAIRS.find((entry) => entry.enhanced === systemId || entry.expansion === systemId);
  if (!pair) return null;
  const before = atlasValue(data, pair.baseline, metricId);
  const after = atlasValue(data, systemId, metricId);
  return isRecorded(before) && isRecorded(after) ? after - before : null;
}

function boxesOverlap(a, b, pad = 4) {
  return (
    a.left - pad < b.right &&
    a.right + pad > b.left &&
    a.top - pad < b.bottom &&
    a.bottom + pad > b.top
  );
}

/**
 * Deterministic 2D label placement for Frontier scatter points.
 * Prioritizes the active selection and best-quality system, places value tags
 * where they avoid axis ticks and already-placed labels, and suppresses dense
 * secondary labels instead of letting them overlap into unreadable text.
 */
export function frontierLabelLayout(
  points,
  { selected, bestId, maxTime, geometry = { x0: 105, x1: 895, y0: 70, y1: 385, xSpan: 790, ySpan: 315 }, frontierIds = new Set() } = {},
) {
  if (!Array.isArray(points) || !points.length) return [];
  const safeMaxTime = Math.max(maxTime || 0.1, 0.1);
  const toX = (t) => geometry.x0 + (t / safeMaxTime) * geometry.xSpan;
  const toY = (v) => geometry.y1 - v * geometry.ySpan;

  // Reserve space around every plotted marker so labels avoid covering dots.
  const occupied = points.map((p) => {
    const px = toX(p.x);
    const py = toY(p.y);
    return { left: px - 10, right: px + 10, top: py - 10, bottom: py + 10 };
  });

  const priority = (point) => {
    if (point.id === selected) return 0;
    if (point.id === bestId) return 1;
    if (frontierIds.has(point.id)) return 2;
    return 3;
  };

  const ordered = points
    .map((point) => ({ ...point, px: toX(point.x), py: toY(point.y) }))
    .sort((a, b) => priority(a) - priority(b) || b.y - a.y || a.px - b.px);

  const placements = new Map();
  const minX = geometry.x0 + 8;
  const maxX = geometry.x1 - 4;
  const minY = geometry.y0 - 22;
  const maxY = geometry.y1 - 4;

  const makeBox = (cx, cy, width, height, anchor) => {
    const left = anchor === 'start' ? cx : anchor === 'end' ? cx - width : cx - width / 2;
    return { left, right: left + width, top: cy - height + 4, bottom: cy + 4 };
  };

  const insideBounds = (box) =>
    box.left >= minX && box.right <= maxX && box.top >= minY && box.bottom <= maxY;

  for (const point of ordered) {
    const isActive = point.id === selected;
    const isBest = point.id === bestId;

    // Active callout is wider and placed cleanly with a leader line.
    if (isActive) {
      const labelWidth = Math.max(150, (point.labelText?.length || 22) * 7.2);
      const labelHeight = 24;
      const anchor = point.px < geometry.x0 + 130 ? 'start' : point.px > geometry.x1 - 130 ? 'end' : 'middle';
      const baseX = anchor === 'start'
        ? Math.max(minX, point.px + 12)
        : anchor === 'end'
          ? Math.min(maxX, point.px - 12)
          : point.px;
      const candidates = [
        { x: baseX, y: Math.max(minY + labelHeight, point.py - 28), anchor },
        { x: Math.max(minX, Math.min(maxX - labelWidth, point.px + 18)), y: Math.max(minY + labelHeight, point.py - 16), anchor: 'start' },
        { x: Math.min(maxX, Math.max(minX + labelWidth, point.px - 18)), y: Math.max(minY + labelHeight, point.py - 16), anchor: 'end' },
        { x: baseX, y: Math.min(maxY, point.py + 36), anchor },
      ];
      const chosen = candidates.find((cand) => {
        const box = makeBox(cand.x, cand.y, labelWidth, labelHeight, cand.anchor);
        return insideBounds(box) && !occupied.some((other) => boxesOverlap(box, other, 3));
      }) || candidates[0];
      const box = makeBox(chosen.x, chosen.y, labelWidth, labelHeight, chosen.anchor);
      occupied.push(box);
      placements.set(point.id, {
        ...point,
        showValue: false,
        showActiveCallout: true,
        showBestBadge: isBest,
        callout: chosen,
        calloutBox: box,
      });
      continue;
    }

    // Best badge (when not already the selected point)
    let bestBadge = null;
    if (isBest) {
      const bw = 56;
      const bh = 16;
      const anchor = point.px < geometry.x0 + 48 ? 'start' : point.px > geometry.x1 - 48 ? 'end' : 'middle';
      const bx = anchor === 'start' ? point.px + 12 : anchor === 'end' ? point.px - 12 : point.px;
      const badgeCandidates = [
        { x: bx, y: Math.max(minY + bh, point.py - 18), anchor },
        { x: Math.max(minX, point.px + 14), y: Math.max(minY + bh, point.py - 12), anchor: 'start' },
        { x: Math.min(maxX, point.px - 14), y: Math.max(minY + bh, point.py - 12), anchor: 'end' },
      ];
      const chosenBadge = badgeCandidates.find((cand) => {
        const bBox = makeBox(cand.x, cand.y, bw, bh, cand.anchor);
        return insideBounds(bBox) && !occupied.some((other) => boxesOverlap(bBox, other, 2));
      }) || badgeCandidates[0];
      occupied.push(makeBox(chosenBadge.x, chosenBadge.y, bw, bh, chosenBadge.anchor));
      bestBadge = chosenBadge;
    }

    // Compact numeric value label (width ~ 48px for 0.3232)
    // Prefer above/below offsets first so labels stay clear of horizontal Pareto lines.
    const vw = 48;
    const vh = 15;
    const candidates = [
      { x: point.px, y: point.py - 16, anchor: 'middle' },
      { x: point.px + 12, y: point.py - 14, anchor: 'start' },
      { x: point.px - 12, y: point.py - 14, anchor: 'end' },
      { x: point.px, y: point.py + 24, anchor: 'middle' },
      { x: point.px + 14, y: point.py + 21, anchor: 'start' },
      { x: point.px - 14, y: point.py + 21, anchor: 'end' },
      { x: point.px + 14, y: point.py + 5, anchor: 'start' },
      { x: point.px - 14, y: point.py + 5, anchor: 'end' },
    ];
    const chosen = candidates.find((cand) => {
      const box = makeBox(cand.x, cand.y, vw, vh, cand.anchor);
      return insideBounds(box) && !occupied.some((other) => boxesOverlap(box, other, 3));
    });

    if (chosen) {
      occupied.push(makeBox(chosen.x, chosen.y, vw, vh, chosen.anchor));
    }

    placements.set(point.id, {
      ...point,
      showValue: Boolean(chosen),
      valuePos: chosen || null,
      showActiveCallout: false,
      showBestBadge: isBest,
      bestBadge,
    });
  }

  return points.map((point) => placements.get(point.id));
}