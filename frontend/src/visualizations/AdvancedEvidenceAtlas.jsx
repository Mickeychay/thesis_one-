import { useMemo, useState } from 'react';
import {
  ATLAS_PAIRS, atlasMetrics, atlasSystem, atlasValue, distributionDensity, distributionSummary,
  isRecorded, pairedChanges, paretoPoints,
} from './evidenceAtlasData.js';
import './AdvancedEvidenceAtlas.css';
import MeasurementInspector from './MeasurementInspector.jsx';
import { atlasInspectionPoints } from './atlasInspection.js';

const VIEWS = [
  { id: 'parallel', icon: 'polyline', name: 'เส้นทางหลายมิติ', english: 'Parallel coordinates' },
  { id: 'paired', icon: 'compare_arrows', name: 'ผลต่างรายคู่', english: 'Paired dumbbell' },
  { id: 'distribution', icon: 'waterfall_chart', name: 'การกระจายรายเคส', english: 'Raincloud distribution' },
  { id: 'frontier', icon: 'scatter_plot', name: 'คุณภาพ × เวลา', english: 'Pareto frontier' },
];
const fmt = (value, digits = 3) => isRecorded(value) ? value.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits }) : '—';
const glyph = (name) => <span className="material-symbols-outlined" aria-hidden="true">{name}</span>;
const activate = (handler) => (event) => {
  if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); handler(); }
};

function SystemMarker({ meta, x, y, radius = 5 }) {
  return meta.expanded
    ? <rect x={x - radius * 0.8} y={y - radius * 0.8} width={radius * 1.6} height={radius * 1.6} transform={`rotate(45 ${x} ${y})`} fill="var(--ea-stage)" stroke={meta.color} strokeWidth="2" />
    : <circle cx={x} cy={y} r={radius} fill={meta.enhanced ? meta.color : 'var(--ea-stage)'} stroke={meta.color} strokeWidth="2" />;
}

function Grid({ x1 = 178, x2 = 930, y1 = 76, y2 = 365, vertical = false }) {
  return <g className="ea-grid">{[0, 0.25, 0.5, 0.75, 1].map((value) => vertical
    ? <g key={value}><line x1={x1 + (x2 - x1) * value} x2={x1 + (x2 - x1) * value} y1={y1} y2={y2} /><text x={x1 + (x2 - x1) * value} y={y2 + 27} textAnchor="middle">{value.toFixed(2)}</text></g>
    : <g key={value}><line x1={x1} x2={x2} y1={y2 - (y2 - y1) * value} y2={y2 - (y2 - y1) * value} /><text x={x1 - 18} y={y2 - (y2 - y1) * value + 4} textAnchor="end">{value.toFixed(2)}</text></g>)}</g>;
}

function NoMeasurements({ children }) {
  return <div className="ea-no-data">{glyph('query_stats')}<h3>ยังไม่มีค่าที่ใช้วาดมุมมองนี้</h3><p>{children}</p></div>;
}

function MeasurementMarker({ inspection }) {
  if (!inspection) return null;
  return <g className="ea-inspect-marker" transform={`translate(${inspection.x} ${inspection.y})`} pointerEvents="none"><circle r="13" fill="none" stroke="var(--ea-teal)" strokeWidth="1.5" /><circle r="5" fill="var(--ea-teal)" stroke="var(--ea-stage)" strokeWidth="2" /><path d="M-23,0h7 M16,0h7 M0,-23v7 M0,16v7" stroke="var(--ea-teal)" strokeOpacity=".75" /></g>;
}

function ParallelChart({ data, metrics, selected, onSelect, inspection }) {
  if (metrics.length < 2) return <NoMeasurements>ต้องมีอย่างน้อยสองมาตรวัดคุณภาพที่บันทึกจริง ลองเลือกผลต่างรายคู่เพื่ออ่านค่าที่มีอยู่</NoMeasurements>;
  const x = (index) => 178 + index * 752 / (metrics.length - 1);
  const y = (value) => 365 - value * 289;
  const sorted = data.systems.slice().sort((a, b) => Number(a.id === selected) - Number(b.id === selected));
  return <div className="ea-scroll"><svg viewBox="0 0 1000 440" className="ea-svg" role="group" aria-label="เส้นทางคะแนนหลายมิติ ทุกแกนมีช่วงศูนย์ถึงหนึ่ง เลือกระบบจากคำอธิบายสัญลักษณ์เพื่ออ่านค่าจริง">
    <title>Parallel coordinates ของมาตรวัดคุณภาพที่บันทึกไว้</title><desc>เส้นประยาวคือ Baseline เส้นประจุดคือ Query Expansion เส้นทึบคือ H2L สีแยกตระกูลกลยุทธ์ ช่องที่ไม่มีค่าไม่ถูกแทนด้วยศูนย์</desc>
    <Grid />
    {metrics.map((metric, index) => <g key={metric.id}><line className="ea-axis" x1={x(index)} x2={x(index)} y1="76" y2="365" /><text className="ea-axis-label" x={x(index)} y="44" textAnchor="middle">{metric.label}</text></g>)}
    {sorted.map((system) => {
      const meta = atlasSystem(system.id);
      const coords = metrics.map((metric, index) => ({ x: x(index), value: atlasValue(data, system.id, metric.id), metric }));
      const path = coords.map((point, index) => point.value === null ? '' : `${index && coords[index - 1].value !== null ? 'L' : 'M'}${point.x},${y(point.value)}`).join(' ');
      const active = system.id === selected;
      return <g key={system.id} className="ea-series" style={{ '--ea-line-color': meta.color, opacity: active ? 1 : 0.3 }}>
        <path d={path} fill="none" stroke={meta.color} strokeWidth={active ? 3.5 : 1.6} strokeDasharray={meta.enhanced ? undefined : meta.expanded ? '2 5' : '7 6'} />
        {coords.filter((point) => point.value !== null).map((point) => <g key={point.metric.id} role="button" tabIndex="0" aria-label={`${meta.name}, ${point.metric.label}: ${fmt(point.value)}`} onClick={() => onSelect(system.id, point.metric.id)} onKeyDown={activate(() => onSelect(system.id, point.metric.id))}>
          <circle className="ea-hit-target" cx={point.x} cy={y(point.value)} r="13" /><SystemMarker meta={meta} x={point.x} y={y(point.value)} radius={active ? 5 : 3} />
          <title>{meta.name} · {point.metric.label} = {fmt(point.value, 4)}</title>{active && <text className="ea-point-value" x={point.x + (point.x === 178 ? 10 : point.x === 930 ? -10 : 0)} y={y(point.value) - 14} textAnchor={point.x === 178 ? 'start' : point.x === 930 ? 'end' : 'middle'}>{fmt(point.value)}</text>}
        </g>)}
      </g>;
    })}
    <MeasurementMarker inspection={inspection} /><text className="ea-axis-caption" x="554" y="420" textAnchor="middle">ค่าคะแนนจริง 0–1 · ทุกแกนใช้สเกลเดียวกัน · ค่าสูงอยู่ด้านบน</text>
  </svg></div>;
}

function PairedChart({ data, metric, onSelect, inspection }) {
  const pairs = pairedChanges(data, metric.id);
  if (!pairs.length) return <NoMeasurements>ยังไม่มีผล Baseline หรือ H2L ของมาตรวัดนี้</NoMeasurements>;
  const bottom = 80 + pairs.length * 86;
  const x = (value) => 178 + value * 590;
  return <div className="ea-scroll"><svg className="ea-svg" viewBox={`0 0 1000 ${bottom + 85}`} role="group" aria-label={`ผลต่าง ${metric.label} ของ Baseline และ H2L ในแต่ละตระกูล`}>
    <title>Paired dumbbell · {metric.label}</title><Grid x2={768} y1={55} y2={bottom} vertical />
    <text className="ea-axis-label" x="915" y="33" textAnchor="end">H2L − Baseline</text>
    {pairs.map((pair, index) => {
      const y = 92 + index * 86;
      return <g key={pair.family} className="ea-paired-row" role="button" tabIndex="0" aria-label={`${pair.family}: Baseline ${fmt(pair.before)}, H2L ${fmt(pair.after)}, ผลต่าง ${fmt(pair.delta)}`} onClick={() => onSelect(pair.after === null ? pair.baseline : pair.enhanced)} onKeyDown={activate(() => onSelect(pair.after === null ? pair.baseline : pair.enhanced))}>
        <rect className="ea-hit-target" x="20" y={y - 35} width="950" height="73" rx="8" /><text className="ea-row-label" x="145" y={y + 5} textAnchor="end">{pair.family}</text>
        {pair.before !== null && pair.after !== null && <line x1={x(pair.before)} x2={x(pair.after)} y1={y} y2={y} stroke={pair.color} strokeWidth="4" strokeOpacity="0.55" />}
        {pair.before !== null && <g><circle cx={x(pair.before)} cy={y} r="7" stroke={pair.color} fill="var(--ea-stage)" strokeWidth="2.5" /><text className="ea-value-muted" x={x(pair.before)} y={y - 16} textAnchor="middle">{fmt(pair.before)}</text></g>}
        {pair.after !== null && <g><circle cx={x(pair.after)} cy={y} r="7" fill={pair.color} /><text className="ea-point-value" x={x(pair.after)} y={y + 27} textAnchor="middle">{fmt(pair.after)}</text></g>}
        <text className="ea-delta-value" x="915" y={y + 6} style={{ fill: pair.delta > 0 ? 'var(--ea-teal)' : pair.delta < 0 ? 'var(--ea-amber)' : 'var(--ea-muted)' }} textAnchor="end">{pair.delta === null ? '—' : `${pair.delta > 0 ? '+' : ''}${fmt(pair.delta)}`}</text>
      </g>;
    })}<MeasurementMarker inspection={inspection} /><text className="ea-axis-caption" x="473" y={bottom + 67} textAnchor="middle">{metric.label} · คะแนนจริง 0–1 · วงกลมโปร่ง Baseline / วงกลมทึบ H2L</text>
  </svg></div>;
}

function DistributionChart({ data, metric, selected, onSelect, inspection }) {
  const rows = useMemo(() => data.systems.map((system) => {
    const summary = distributionSummary(data.cases.map((row) => row.values?.[system.id]?.[metric.id]));
    return { ...system, summary, density: distributionDensity(summary) };
  }).filter((row) => row.summary.n), [data, metric.id]);
  if (!rows.length) return <NoMeasurements>Raincloud ต้องใช้ค่ารายเคสจาก artifact เดียวกัน จึงไม่ประมาณการกระจายจากค่าเฉลี่ยรวม</NoMeasurements>;
  const x = (value) => 220 + value * 710;
  const bottom = 68 + rows.length * 68;
  return <div className="ea-scroll"><svg className="ea-svg" viewBox={`0 0 1000 ${bottom + 68}`} role="group" aria-label={`การกระจาย ${metric.label} ของเคสที่บันทึกไว้ แสดงจุดรายเคส มัธยฐานและควอไทล์`}>
    <title>Raincloud distribution · {metric.label}</title><Grid x1={220} x2={930} y1={38} y2={bottom} vertical />
    {rows.map((row, index) => {
      const meta = atlasSystem(row.id);
      const summary = row.summary;
      const y = 70 + index * 68;
      const density = row.density;
      const maxDensity = Math.max(...density.map((point) => point.density), 1);
      const path = density.length ? `M${x(0)},${y} ${density.map((point) => `L${x(point.x)},${y - point.density / maxDensity * 25}`).join(' ')} L${x(1)},${y} Z` : '';
      return <g className="ea-distribution-row" key={row.id} opacity={row.id === selected ? 1 : 0.82} role="button" tabIndex="0" aria-label={`${meta.name}, ${summary.n} เคส, มัธยฐาน ${fmt(summary.median)}, ควอไทล์ ${fmt(summary.q1)} ถึง ${fmt(summary.q3)}`} onClick={() => onSelect(row.id)} onKeyDown={activate(() => onSelect(row.id))}>
        <rect className="ea-hit-target" x="10" y={y - 33} width="960" height="65" rx="8" /><text className="ea-row-label" x="190" y={y - 1} textAnchor="end">{meta.name}</text><text className="ea-value-muted" x="190" y={y + 17} textAnchor="end">n = {summary.n} · median {fmt(summary.median)}</text>
        <path d={path} fill={meta.color} fillOpacity="0.3" stroke={meta.color} strokeWidth="1.3" />
        <line x1={x(summary.min)} x2={x(summary.max)} y1={y + 14} y2={y + 14} stroke={meta.color} />
        <rect x={x(summary.q1)} y={y + 7} width={Math.max(1, x(summary.q3) - x(summary.q1))} height="14" fill={meta.color} fillOpacity="0.55" rx="2" />
        <line x1={x(summary.median)} x2={x(summary.median)} y1={y + 5} y2={y + 23} stroke="var(--ea-text)" strokeWidth="2" />
        {summary.values.map((value, pointIndex) => <circle key={pointIndex} cx={x(value)} cy={y + 29 + (pointIndex % 4) * 1.5} r="1.5" fill={meta.color} opacity="0.45"><title>{meta.name} · ค่ารายเคส {fmt(value, 4)}</title></circle>)}
      </g>;
    })}<MeasurementMarker inspection={inspection} /><text className="ea-axis-caption" x="575" y={bottom + 57} textAnchor="middle">{metric.label} · ค่ารายเคสจริง 0–1</text>
  </svg></div>;
}

function FrontierChart({ data, metric, selected, onSelect, inspection }) {
  const points = data.systems.map((system) => ({ id: system.id, x: atlasValue(data, system.id, 'retrieval_time'), y: atlasValue(data, system.id, metric.id) })).filter((point) => point.x !== null && point.y !== null);
  if (!points.length) return <NoMeasurements>ต้องมีคะแนนคุณภาพและเวลาค้นคืนของระบบเดียวกันจาก artifact นี้ จึงจะเปรียบเทียบ trade-off ได้</NoMeasurements>;
  const frontier = paretoPoints(points);
  const frontierIds = new Set(frontier.map((point) => point.id));
  const maxTime = Math.max(...points.map((point) => point.x), 0.1) * 1.12;
  const x = (value) => 105 + value / maxTime * 790;
  const y = (value) => 385 - value * 315;
  const frontierPath = frontier.map((point, index) => `${index ? 'L' : 'M'}${x(point.x)},${y(point.y)}`).join(' ');
  return <div className="ea-scroll"><svg className="ea-svg" viewBox="0 0 1000 480" role="group" aria-label={`${metric.label} เทียบเวลาค้นคืนวินาที เส้นขอบแสดงระบบที่ไม่ถูกระบบอื่นครอบงำด้านทั้งคุณภาพและเวลา`}>
    <title>Pareto frontier · {metric.label} × retrieval latency</title><Grid x1={105} x2={895} y1={70} y2={385} />
    {[0, 0.25, 0.5, 0.75, 1].map((ratio) => <g className="ea-grid" key={ratio}><line x1={x(maxTime * ratio)} x2={x(maxTime * ratio)} y1="70" y2="385" /><text x={x(maxTime * ratio)} y="415" textAnchor="middle">{fmt(maxTime * ratio, 2)}</text></g>)}
    <text className="ea-axis-label" x="105" y="38">{metric.label} ↑ คุณภาพสูง</text><text className="ea-frontier-hint" x="895" y="38" textAnchor="end">เป้าหมาย: ซ้ายบน</text>
    <path d={`${frontierPath} ${frontier.length ? `L${x(frontier.at(-1).x)},385 L${x(frontier[0].x)},385 Z` : ''}`} fill="url(#ea-frontier-shade)" stroke="none" />
    <defs><linearGradient id="ea-frontier-shade" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="var(--ea-teal)" stopOpacity="0.12" /><stop offset="100%" stopColor="var(--ea-teal)" stopOpacity="0" /></linearGradient></defs>
    <path d={frontierPath} fill="none" stroke="var(--ea-teal)" strokeWidth="1.5" strokeDasharray="5 6" />
    {points.map((point) => {
      const meta = atlasSystem(point.id); const active = point.id === selected;
      const labelY = Math.max(61, y(point.y) - 27);
      const labelX = Math.max(185, Math.min(825, x(point.x)));
      return <g key={point.id} role="button" tabIndex="0" className="ea-scatter-point" opacity={active ? 1 : 0.75} onClick={() => onSelect(point.id)} onKeyDown={activate(() => onSelect(point.id))} aria-label={`${meta.name}: ${metric.label} ${fmt(point.y)}, เวลา ${fmt(point.x)} วินาที${frontierIds.has(point.id) ? ', อยู่บน Pareto frontier' : ''}`}>
        <circle className="ea-hit-target" cx={x(point.x)} cy={y(point.y)} r="17" />{frontierIds.has(point.id) && <circle cx={x(point.x)} cy={y(point.y)} r={active ? 14 : 11} fill="none" stroke={meta.color} strokeOpacity="0.45" />}
        <SystemMarker meta={meta} x={x(point.x)} y={y(point.y)} radius={active ? 7 : 5} />
        {active && <><line x1={x(point.x)} x2={labelX} y1={y(point.y) - 11} y2={labelY + 6} stroke={meta.color} strokeOpacity="0.7" /><text className="ea-scatter-label" x={labelX} y={labelY} textAnchor="middle">{meta.name} · {fmt(point.y)} / {fmt(point.x, 2)} s</text></>}<title>{meta.name} · {metric.label} {fmt(point.y, 4)} · {fmt(point.x, 3)} วินาที</title>
      </g>;
    })}<MeasurementMarker inspection={inspection} /><text className="ea-axis-caption" x="500" y="458" textAnchor="middle">← ค้นคืนเร็วกว่า · เวลาเฉลี่ยต่อครั้ง (วินาที) · แกนเวลาเป็นเชิงเส้น</text>
  </svg></div>;
}

export default function AdvancedEvidenceAtlas({ data }) {
  const [view, setView] = useState('parallel');
  const [metricId, setMetricId] = useState('nDCG@10');
  const [systemId, setSystemId] = useState('h2l-hybrid');
  const [showValues, setShowValues] = useState(false);
  const [inspectionState, setInspection] = useState(null);
  const inspection = inspectionState?.view === view && inspectionState?.sourceMetric === metricId ? inspectionState : null;
  const quality = data.metrics.filter((metric) => metric.bounded);
  const { metric, metrics, inspectionPoints } = useMemo(() => {
    const available = data.metrics.filter((entry) => entry.bounded);
    const metric = available.find((entry) => entry.id === metricId) || available.find((entry) => entry.id.startsWith('nDCG@')) || available[0];
    const metrics = atlasMetrics(data, metric?.id);
    return { metric, metrics, inspectionPoints: metric ? atlasInspectionPoints(data, view, metrics, metric) : [] };
  }, [data, view, metricId]);
  const requestedSystem = data.systems.some((system) => system.id === systemId) ? systemId : data.systems[0]?.id;
  const committed = view === 'paired' && atlasSystem(requestedSystem).expanded ? ATLAS_PAIRS.find((pair) => pair.expansion === requestedSystem)?.enhanced : requestedSystem;
  const selected = inspection?.systemId || committed;
  const readingMetric = data.metrics.find((entry) => entry.id === inspection?.metricId) || metric;
  if (!metric || !selected) return <NoMeasurements>artifact นี้ไม่มีค่าคุณภาพที่ใช้เปรียบเทียบได้</NoMeasurements>;
  const active = atlasSystem(selected);
  const value = inspection?.caseId ? inspection.value : atlasValue(data, selected, readingMetric.id);
  const aggregate = data.aggregates.find((row) => row.systemId === selected && row.metricId === readingMetric.id);
  const paired = pairedChanges(data, readingMetric.id).find((pair) => pair.family === active.family);
  const selectedDistribution = distributionSummary(data.cases.map((row) => row.values?.[selected]?.[readingMetric.id]));
  const selectedTime = atlasValue(data, selected, 'retrieval_time');
  const frontier = paretoPoints(data.systems.map((system) => ({ id: system.id, x: atlasValue(data, system.id, 'retrieval_time'), y: atlasValue(data, system.id, readingMetric.id) })));
  const legendSystems = view === 'paired' ? data.systems.filter((system) => ATLAS_PAIRS.some((pair) => pair.baseline === system.id || pair.enhanced === system.id)) : data.systems;
  const onSelect = (id, selectedMetric) => { setInspection(null); setSystemId(id); if (selectedMetric) setMetricId(selectedMetric); };
  const reading = {
    parallel: { title: 'หนึ่งเส้นทาง · หลายมุมมองคุณภาพ', note: 'อ่านรูปแบบคะแนนแยกแต่ละแกน ไม่รวมความสูงหรือพื้นที่เป็นคะแนนเดียว เส้นขาดตรงช่องที่ไม่มีข้อมูล' },
    paired: { title: 'เห็นผลต่างของ H2L ในแต่ละกลยุทธ์', note: 'ระยะระหว่างจุดคือผลต่างของค่าเฉลี่ยที่บันทึกจริง เป็นการเปรียบเทียบเชิงพรรณนา ไม่ใช่ผลทดสอบนัยสำคัญ' },
    distribution: { title: 'มองให้ลึกกว่าค่าเฉลี่ย', note: 'จุดคือค่ารายเคส เส้นกลางคือมัธยฐาน กล่องคือควอไทล์ 25–75% รูปทรง KDE ปรับความสูงแยกแต่ละแถวเพื่อให้เห็นรูปร่าง จึงไม่ใช้ความสูงเทียบความหนาแน่นข้ามระบบ และไม่ใช่ช่วงความเชื่อมั่น' },
    frontier: { title: 'คุณภาพที่ได้ · เวลาที่ใช้', note: 'วงแหวนระบุระบบบน Pareto frontier: ไม่มีระบบอื่นที่เร็วกว่าโดยคุณภาพไม่ต่ำกว่า หรือคุณภาพสูงกว่าโดยไม่ช้ากว่า ไม่ได้หมายถึงนัยสำคัญทางสถิติ' },
  }[view];
  return <section className="ea-atlas" aria-labelledby="ea-title">
    <div className="ea-heading"><div><span className="ea-eyebrow">RETRIEVAL INTELLIGENCE / EVIDENCE ATLAS</span><h2 id="ea-title">อ่านหลักฐานให้เห็นภาพรวม</h2><p>สำรวจผลจริงแบบเชื่อมโยง · เลือกระบบหรือจุดข้อมูลเพื่ออ่านตัวเลข</p></div><div className="ea-recorded"><span />Recorded data only</div></div>
    <div className="ea-topline"><div><strong>{data.systems.length}</strong><span>ระบบที่มีผลบันทึก</span></div><div><strong>{data.source.datasetSize ?? '—'}</strong><span>ตัวอย่างในชุดทดสอบ</span></div><div><strong>{metrics.length}</strong><span>มิติคุณภาพในภาพรวม</span></div><label>มาตรวัดที่สนใจ<select value={metric.id} onChange={(event) => { setInspection(null); setMetricId(event.target.value); }}>{quality.map((entry) => <option value={entry.id} key={entry.id}>{entry.label}</option>)}</select></label></div>
    <div className="ea-view-tabs" role="group" aria-label="กราฟวิเคราะห์ขั้นสูง">{VIEWS.map((entry) => <button type="button" key={entry.id} aria-pressed={view === entry.id} onClick={() => { setInspection(null); setView(entry.id); }}>{glyph(entry.icon)}<span>{entry.name}<small>{entry.english}</small></span></button>)}</div>
    <div className="ea-body"><div className="ea-chart-stage"><div className="ea-chart-heading"><div><span className="ea-eyebrow">{VIEWS.find((entry) => entry.id === view).english}</span><h3>{reading.title}</h3></div><span className="ea-unit-chip">{view === 'parallel' ? 'ทุกแกน 0–1' : metric.label}</span></div>
      <div className="ea-inspection-toolbar"><span>{glyph('drag_pan')}ชี้หรือลากเพื่ออ่านค่าจุดที่ใกล้ที่สุด · คลิกเพื่อปักหมุด</span>{inspection && <button type="button" onClick={() => setInspection(null)}>{glyph('close')}{inspection.pinned ? 'เลิกปักหมุด' : 'ล้างค่าที่ชี้'}</button>}</div>
      <MeasurementInspector points={inspectionPoints} inspection={inspection} onInspect={(point) => setInspection(point ? { ...point, view, sourceMetric: metricId } : null)}>
      {view === 'parallel' && <ParallelChart data={data} metrics={metrics} selected={selected} onSelect={onSelect} inspection={inspection} />}
      {view === 'paired' && <PairedChart data={data} metric={metric} onSelect={onSelect} inspection={inspection} />}
      {view === 'distribution' && <DistributionChart data={data} metric={metric} selected={selected} onSelect={onSelect} inspection={inspection} />}
      {view === 'frontier' && <FrontierChart data={data} metric={metric} selected={selected} onSelect={onSelect} inspection={inspection} />}
      </MeasurementInspector>
      <div className="ea-legend" aria-label="เลือกระบบเพื่อเน้นข้อมูล">{legendSystems.map((system) => { const meta = atlasSystem(system.id); return <button type="button" key={system.id} aria-pressed={system.id === selected} onClick={() => onSelect(system.id)} style={{ '--ea-line-color': meta.color }}><i className={meta.enhanced ? '' : meta.expanded ? 'ea-expansion' : 'ea-dashed'} /><span>{meta.name}</span></button>; })}</div>
    </div><aside className="ea-reading" aria-live="polite" aria-atomic="true"><span className="ea-eyebrow">{inspection?.pinned ? 'PINNED MEASUREMENT' : inspection ? 'LIVE MEASUREMENT' : 'SELECTED MEASUREMENT'}</span><div className="ea-reading-name" style={{ '--ea-line-color': active.color }}><i />{active.name}</div><h3>{readingMetric.label}</h3><div className="ea-big-number">{fmt(value, 4)}<small>/ 1</small></div><p className="ea-sample-size">{inspection?.caseId ? `ค่ารายเคส ${inspection.caseId} · จากข้อมูลที่บันทึกไว้` : `ค่าเฉลี่ยจาก ${aggregate?.n ?? 'ไม่ระบุจำนวน'} รายการที่มีค่า`}</p><div className="ea-reading-rule" />{view === 'frontier' ? <dl><dt>เวลาเฉลี่ยต่อครั้ง</dt><dd>{fmt(selectedTime, 3)} s</dd><dt>Pareto frontier</dt><dd>{selectedTime === null || value === null ? 'ไม่มีคู่ข้อมูล' : frontier.some((point) => point.id === selected) ? 'อยู่บน frontier' : 'มีระบบอื่นครอบงำ'}</dd><dt>มิติที่เปรียบเทียบ</dt><dd>คุณภาพ / เวลา</dd></dl> : view === 'distribution' ? <dl><dt>เคสที่มีค่าบันทึก</dt><dd>{selectedDistribution.n}</dd><dt>มัธยฐาน</dt><dd>{fmt(selectedDistribution.median, 4)}</dd><dt>ควอไทล์ 25–75%</dt><dd>{fmt(selectedDistribution.q1)} – {fmt(selectedDistribution.q3)}</dd></dl> : <dl><dt>Baseline ของตระกูล</dt><dd>{fmt(paired?.before, 4)}</dd><dt>H2L ของตระกูล</dt><dd>{fmt(paired?.after, 4)}</dd><dt>H2L − Baseline</dt><dd className={paired?.delta > 0 ? 'ea-positive' : ''}>{isRecorded(paired?.delta) ? `${paired.delta > 0 ? '+' : ''}${fmt(paired.delta, 4)}` : '—'}</dd></dl>}<p className="ea-metric-description">{readingMetric.description}</p><p className="ea-reading-caution">เป็นมาตรวัดการค้นคืนเอกสาร ไม่ใช่คะแนนสุขภาพจิตหรือผลวินิจฉัย</p></aside></div>
    <div className="ea-chart-explainer">{glyph('info')}<p>{reading.note}{view === 'distribution' && ' หากเคสเดียวมีหลายรายการ ใช้ค่าเฉลี่ยรายเคสตามสัญญาข้อมูลของ artifact'}</p></div>
    <div className="ea-values-toolbar"><span>ประยาว ○ Baseline · ประจุด ◇ Query expansion · ทึบ ● H2L</span><button type="button" aria-expanded={showValues} onClick={() => setShowValues(!showValues)}>{glyph(showValues ? 'expand_less' : 'table_chart')}{showValues ? 'ซ่อนตารางตัวเลข' : 'ดูค่าจริงทุกระบบ'}</button></div>
    {showValues && <div className="ea-values"><table><caption>ค่าจริงจาก artifact · {metric.label} · ช่องที่ไม่มีข้อมูลแสดงเป็น —</caption><thead><tr><th scope="col">ระบบ</th>{metrics.map((entry) => <th scope="col" key={entry.id}>{entry.label}</th>)}</tr></thead><tbody>{data.systems.map((system) => <tr key={system.id}><th scope="row"><button type="button" onClick={() => onSelect(system.id)} aria-pressed={system.id === selected}>{atlasSystem(system.id).name}</button></th>{metrics.map((entry) => <td key={entry.id}>{fmt(atlasValue(data, system.id, entry.id), 4)}</td>)}</tr>)}</tbody></table></div>}
  </section>;
}
