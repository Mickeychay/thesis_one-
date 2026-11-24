import { atlasValue, pairedChanges, isRecorded } from './evidenceAtlasData.js';

/** Use the chart's coordinates and original observations; never interpolate scores. */
export function atlasInspectionPoints(data, view, metrics, metric) {
  if (view === 'parallel') return metrics.length < 2 ? [] : data.systems.flatMap((system) => metrics.flatMap((entry, index) => {
    const value = atlasValue(data, system.id, entry.id);
    return value === null ? [] : [{ systemId: system.id, metricId: entry.id, label: entry.label, value, x: 178 + index * 752 / (metrics.length - 1), y: 365 - value * 289 }];
  }));
  if (view === 'paired') return pairedChanges(data, metric.id).flatMap((pair, index) => [
    { systemId: pair.baseline, value: pair.before }, { systemId: pair.enhanced, value: pair.after },
  ].filter((point) => isRecorded(point.value)).map((point) => ({ ...point, metricId: metric.id, label: metric.label, x: 178 + point.value * 590, y: 92 + index * 86 })));
  if (view === 'distribution') {
    const rows = data.systems.map((system) => ({ ...system, cases: data.cases.filter((row) => isRecorded(row.values?.[system.id]?.[metric.id])).slice().sort((a, b) => a.values[system.id][metric.id] - b.values[system.id][metric.id]) })).filter((row) => row.cases.length);
    return rows.flatMap((system, index) => system.cases.map((row, pointIndex) => ({ systemId: system.id, metricId: metric.id, label: metric.label, caseId: row.id, value: row.values[system.id][metric.id], x: 220 + row.values[system.id][metric.id] * 710, y: 70 + index * 68 + 29 + (pointIndex % 4) * 1.5 })));
  }
  const points = data.systems.map((system) => ({ systemId: system.id, metricId: metric.id, label: metric.label, time: atlasValue(data, system.id, 'retrieval_time'), value: atlasValue(data, system.id, metric.id) })).filter((point) => point.time !== null && point.value !== null);
  const maxTime = Math.max(...points.map((point) => point.time), 0.1) * 1.12;
  return points.map((point) => ({ ...point, x: 105 + point.time / maxTime * 790, y: 385 - point.value * 315 }));
}

export function nearestMeasurement(points, x, y) {
  return points.reduce((nearest, point) => !nearest || Math.hypot(point.x - x, point.y - y) < Math.hypot(nearest.x - x, nearest.y - y) ? point : nearest, null);
}
