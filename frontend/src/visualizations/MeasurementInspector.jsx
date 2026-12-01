import { useRef } from 'react';
import { atlasSystem } from './evidenceAtlasData.js';
import { nearestMeasurement } from './atlasInspection.js';

export default function MeasurementInspector({ children, points, inspection, onInspect }) {
  const dragging = useRef(false);
  const read = (event, pinned = false, force = false) => {
    if (inspection?.pinned && !force) return;
    const svg = event.currentTarget.querySelector('svg');
    const matrix = svg?.getScreenCTM();
    if (!matrix) return;
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    const nearest = nearestMeasurement(points, point.x, point.y);
    if (!nearest) return;
    // Only inspect the plotted area; labels, legend and horizontal scrollbar stay usable.
    const box = svg.viewBox.baseVal;
    if (point.x < 0 || point.x > box.width || point.y < 0 || point.y > box.height) return;
    const bounds = event.currentTarget.getBoundingClientRect();
    onInspect({
      ...nearest,
      pinned,
      left: Math.max(8, Math.min(Math.max(8, bounds.width - 225), event.clientX - bounds.left + 15)),
      top: Math.max(8, Math.min(Math.max(8, bounds.height - 124), event.clientY - bounds.top - 100)),
    });
  };
  return <div className={`ea-inspection-surface${inspection?.pinned ? ' is-pinned' : ''}`} onPointerMove={(event) => { if (event.pointerType !== 'touch' || dragging.current) read(event, false, dragging.current); }} onPointerLeave={() => { if (!dragging.current && !inspection?.pinned) onInspect(null); }} onPointerDown={(event) => {
    if (event.button !== 0 || !event.target.closest('svg')) return;
    // Touch keeps native horizontal chart scrolling; tap still selects a measurement.
    dragging.current = event.pointerType !== 'touch';
    if (dragging.current) event.currentTarget.setPointerCapture(event.pointerId);
    read(event, false, true);
  }} onPointerUp={(event) => {
    read(event, true, true);
    dragging.current = false;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId);
  }} onPointerCancel={() => { dragging.current = false; }} onClickCapture={(event) => {
    if (!event.target.closest('svg')) return;
    // Keyboard activation is handled by the chart's existing focusable data points.
    if (event.detail === 0) return;
    event.stopPropagation();
    read(event, true, true);
  }}>
    {children}
    {inspection && <div className="ea-inspection-tooltip" style={{ left: inspection.left, top: inspection.top }} role="status"><span>{inspection.pinned ? 'ปักหมุดค่าที่เลือก' : 'ค่าจุดข้อมูลจริง'}</span><strong>{atlasSystem(inspection.systemId).name}</strong>{inspection.caseId && <small>เคส {inspection.caseId}</small>}<div>{inspection.label}<b>{inspection.value.toLocaleString('en-US', { maximumFractionDigits: 4 })}</b></div>{inspection.time !== undefined && <div>เวลาค้นคืน<b>{inspection.time.toFixed(3)} s</b></div>}</div>}
  </div>;
}
