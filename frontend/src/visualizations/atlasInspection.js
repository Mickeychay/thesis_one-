import { atlasValue, pairedChanges, isRecorded } from './evidenceAtlasData.js';
import { parallelPoint, pairedPoint, distributionPoint, frontierPoint } from './atlasGeometry.js';

/** Use the chart's coordinates and original observations; never interpolate scores. */
export function atlasInspectionPoints(data, view, metrics, metric) {
  if (view === 'parallel') return metrics.length < 2 ? [] : data.systems.flatMap((system) => metrics.flatMap((entry, index) => {
    const value = atlasValue(data, system.id, entry.id);
    const point = parallelPoint(index, metrics.length, value);
    return value === null || !point ? [] : [{ systemId: system.id, metricId: entry.id, label: entry.label, value, ...point }];
  }));
  if (view === 'paired') return pairedChanges(data, metric.id).flatMap((pair, index) => [
    { systemId: pair.baseline, value: pair.before }, { systemId: pair.enhanced, value: pair.after },
  ].filter((point) => isRecorded(point.value)).map((point) => {
    const position = pairedPoint(point.value, index);
    return position ? { ...point, metricId: metric.id, label: metric.label, ...position } : null;
  }).filter(Boolean));
  if (view === 'distribution') {
    const rows = data.systems.map((system) => ({ ...system, cases: data.cases.filter((row) => isRecorded(row.values?.[system.id]?.[metric.id])).slice().sort((a, b) => a.values[system.id][metric.id] - b.values[system.id][metric.id]) })).filter((row) => row.cases.length);
    return rows.flatMap((system, index) => system.cases.map((row, pointIndex) => {
      const value = row.values[system.id][metric.id];
      const position = distributionPoint(value, index, pointIndex);
      return position ? { systemId: system.id, metricId: metric.id, label: metric.label, caseId: row.id, value, ...position } : null;
    }).filter(Boolean));
  }
  const points = data.systems.map((system) => ({ systemId: system.id, metricId: metric.id, label: metric.label, time: atlasValue(data, system.id, 'retrieval_time'), value: atlasValue(data, system.id, metric.id) })).filter((point) => point.time !== null && point.value !== null);
  const maxTime = Math.max(...points.map((point) => point.time), 0.1) * 1.12;
  return points.map((point) => {
    const position = frontierPoint(point.time, point.value, maxTime);
    return position ? { ...point, ...position } : null;
  }).filter(Boolean);
}

export function nearestMeasurement(points, x, y) {
  return points.reduce((nearest, point) => !nearest || Math.hypot(point.x - x, point.y - y) < Math.hypot(nearest.x - x, nearest.y - y) ? point : nearest, null);
}
