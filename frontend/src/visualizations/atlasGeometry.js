/**
 * Single source of truth for Evidence Atlas SVG geometry and value→coordinate
 * mapping. Chart components and the keyboard measurement inspector must both use
 * these helpers so hover/keyboard readings can never disagree with the pixels.
 * Missing data keeps `null` all the way to `undefined` positions — never 0.
 */
export const ATLAS_GEOMETRY = {
  parallel: {
    x0: 178, x1: 930, y0: 76, y1: 365, yTop: 76, span: 289,
    width: 1000, height: 440, minLabel: 70, maxLabel: 6,
  },
  paired: {
    x0: 178, x1: 768, rowTop: 92, rowStep: 86, width: 1000, xSpan: 590,
    tickY: 42, baselineX: 573,
  },
  distribution: {
    x0: 220, x1: 930, rowTop: 70, rowStep: 68, width: 1000, xSpan: 710,
    rowOffset: 29, spread: 1.5, jitterBands: 4,
  },
  frontier: {
    x0: 105, x1: 895, y0: 70, y1: 385, yBottom: 385, ySpan: 315,
    xSpan: 790, width: 1000, height: 480,
  },
};

/** Parallel plot: metric index → axis x, score [0,1] → y (missing stays undefined). */
export function parallelPoint(index, count, value) {
  const { x0, x1, y0, y1 } = ATLAS_GEOMETRY.parallel;
  if (value === null || value === undefined || !Number.isFinite(value)) return undefined;
  return {
    x: count < 2 ? (x0 + x1) / 2 : x0 + index * (x1 - x0) / (count - 1),
    y: y1 - value * (y1 - y0),
  };
}

/** Paired before/after: score [0,1] → x within a row. */
export function pairedPoint(value, row) {
  const { x0, xSpan, rowTop, rowStep } = ATLAS_GEOMETRY.paired;
  if (value === null || value === undefined || !Number.isFinite(value)) return undefined;
  return { x: x0 + value * xSpan, y: rowTop + row * rowStep };
}

/** Distribution jitter row: score [0,1] → x inside a system row. */
export function distributionPoint(value, row, pointIndex) {
  const { x0, xSpan, rowTop, rowStep, rowOffset, spread, jitterBands } = ATLAS_GEOMETRY.distribution;
  if (value === null || value === undefined || !Number.isFinite(value)) return undefined;
  return {
    x: x0 + value * xSpan,
    y: rowTop + row * rowStep + rowOffset + (pointIndex % jitterBands) * spread,
  };
}

/** Frontier: retrieval time → x, score [0,1] → y (both must be finite). */
export function frontierPoint(time, value, maxTime) {
  const { x0, xSpan, yBottom, ySpan } = ATLAS_GEOMETRY.frontier;
  if (time === null || time === undefined || value === null || value === undefined
      || !Number.isFinite(time) || !Number.isFinite(value)) return undefined;
  return { x: x0 + (time / maxTime) * xSpan, y: yBottom - value * ySpan };
}