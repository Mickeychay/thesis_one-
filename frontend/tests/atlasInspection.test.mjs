import test from 'node:test';
import assert from 'node:assert/strict';
import { atlasInspectionPoints, nearestMeasurement } from '../src/visualizations/atlasInspection.js';

const data = { systems: [{ id: 'basic' }, { id: 'h2l-hybrid' }], aggregates: [
  { systemId: 'basic', metricId: 'MAP', value: 0 },
  { systemId: 'h2l-hybrid', metricId: 'MAP', value: 0.4 },
  { systemId: 'h2l-hybrid', metricId: 'MRR', value: 0.7 },
], cases: [{ id: 'case-1', values: { basic: { MAP: 0 } } }, { id: 'case-2', values: { basic: { MAP: 0.3 } } }] };
const metric = { id: 'MAP', label: 'MAP' };

test('drag snapping reads real values including zero without filling missing measurements', () => {
  const points = atlasInspectionPoints(data, 'parallel', [metric, { id: 'MRR' }], metric);
  assert.equal(points.length, 3);
  assert.equal(nearestMeasurement(points, 178, 365).value, 0);
  assert.equal(nearestMeasurement(points, 930, 163).value, 0.7);
});

test('distribution inspection retains case identity and exact recorded values', () => {
  const points = atlasInspectionPoints(data, 'distribution', [], metric);
  assert.deepEqual(points.map((point) => [point.caseId, point.value]), [['case-1', 0], ['case-2', 0.3]]);
  assert.equal(nearestMeasurement([], 0, 0), null);
});
