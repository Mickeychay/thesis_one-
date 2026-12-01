import { useMemo, useState } from 'react';
import { AnimatePresence, motion as Motion } from 'framer-motion';
import {
  ATLAS_PAIRS, atlasMetrics, atlasSystem, atlasValue, distributionDensity, distributionSummary,
  isRecorded, pairedChanges, paretoPoints,
} from './evidenceAtlasData.js';
import './AdvancedEvidenceAtlas.css';
import MeasurementInspector from './MeasurementInspector.jsx';
import { atlasInspectionPoints } from './atlasInspection.js';
import { ATLAS_GEOMETRY } from './atlasGeometry.js';
import {
  metricStats, kpiCards, formatSigned, formatPct,
  distributionMean, deltaForSystem, frontierLabelLayout,
} from './atlasDisplay.js';
import {
  atlasReveal, atlasViewTransition, atlasReducedViewTransition, useAtlasMotion, useCountUp,
} from './atlasMotion.js';
import AtlasKpiCards from './AtlasKpiCards.jsx';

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

/** Shared glow + gradient defs — userSpaceOnUse avoids invisible horizontal lines. */
function AtlasDefs({ id, x1 = 178, x2 = 930 }) {
  return <defs>
    <linearGradient id={`ea-grad-${id}`} gradientUnits="userSpaceOnUse" x1={x1} y1="0" x2={x2} y2="0">
      <stop offset="0%" stopColor="var(--ea-cyan)" /><stop offset="48%" stopColor="var(--ea-violet)" /><stop offset="100%" stopColor="var(--ea-teal)" />
    </linearGradient>
    {id === 'frontier' && (
      <linearGradient id="ea-frontier-shade" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="var(--ea-teal)" stopOpacity="0.14" />
        <stop offset="100%" stopColor="var(--ea-teal)" stopOpacity="0" />
      </linearGradient>
    )}
    <filter id={`ea-glow-${id}`} x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="3" result="ea-blur" />
      <feMerge><feMergeNode in="ea-blur" /><feMergeNode in="SourceGraphic" /></feMerge>
    </filter>
  </defs>;
}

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


function ParallelChart({ data, metrics, selected, onSelect, inspection, reduced }) {
  if (metrics.length < 2) return <NoMeasurements>ต้องมีอย่างน้อยสองมาตรวัดคุณภาพที่บันทึกจริง ลองเลือกผลต่างรายคู่เพื่ออ่านค่าที่มีอยู่</NoMeasurements>;
  const { x0, x1, y0, y1 } = ATLAS_GEOMETRY.parallel;
  const x = (index) => x0 + index * (x1 - x0) / (metrics.length - 1);
  const y = (value) => y1 - value * (y1 - y0);
  const sorted = data.systems.slice().sort((a, b) => Number(a.id === selected) - Number(b.id === selected));
  const axisStats = metrics.map((entry) => metricStats(data, entry.id));
  return <div className="ea-scroll"><svg viewBox="0 0 1000 440" className="ea-svg" role="group" aria-label="เส้นทางคะแนนหลายมิติ ทุกแกนมีช่วงศูนย์ถึงหนึ่ง เลือกระบบจากคำอธิบายสัญลักษณ์เพื่ออ่านค่าจริง">
    <title>Parallel coordinates ของมาตรวัดคุณภาพที่บันทึกไว้</title><desc>เส้นประยาวคือ Baseline เส้นประจุดคือ Query Expansion เส้นทึบคือ H2L สีแยกตระกูลกลยุทธ์ ช่องที่ไม่มีค่าไม่ถูกแทนด้วยศูนย์</desc>
    <AtlasDefs id="parallel" x1={x0} x2={x1} />
    <Grid />
    {metrics.map((metric, index) => <g key={metric.id}><line className="ea-axis" x1={x(index)} x2={x(index)} y1={y0} y2={y1} /><text className="ea-axis-label" x={x(index)} y="44" textAnchor="middle">{metric.label}</text>
      {axisStats[index]?.n > 1 && <g className="ea-axis-extrema">
        <text className="ea-extrema-max" x={x(index)} y="387" textAnchor="middle">สูง {fmt(axisStats[index].max)}</text>
        <text className="ea-extrema-min" x={x(index)} y="402" textAnchor="middle">ต่ำ {fmt(axisStats[index].min)}</text>
      </g>}
    </g>)}
    {sorted.map((system) => {
      const meta = atlasSystem(system.id);
      const coords = metrics.map((metric, index) => ({ x: x(index), value: atlasValue(data, system.id, metric.id), metric }));
      const path = coords.map((point, index) => point.value === null ? '' : `${index && coords[index - 1].value !== null ? 'L' : 'M'}${point.x},${y(point.value)}`).join(' ');
      const active = system.id === selected;
      return <g key={system.id} className="ea-series" style={{ '--ea-line-color': meta.color, opacity: active ? 1 : 0.34 }}>
        <Motion.path d={path} fill="none" stroke={active ? 'url(#ea-grad-parallel)' : meta.color} strokeWidth={active ? 3.5 : 1.6} strokeDasharray={meta.enhanced ? undefined : meta.expanded ? '2 5' : '7 6'} filter={active ? 'url(#ea-glow-parallel)' : undefined} initial={reduced ? false : { pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: 1 }} transition={{ duration: reduced ? 0 : 0.55, delay: reduced ? 0 : 0.04, ease: 'easeOut' }} />
        {coords.filter((point) => point.value !== null).map((point) => <g key={point.metric.id} role="button" tabIndex="0" aria-label={`${meta.name}, ${point.metric.label}: ${fmt(point.value)}`} onClick={() => onSelect(system.id, point.metric.id)} onKeyDown={activate(() => onSelect(system.id, point.metric.id))}>
          <circle className="ea-hit-target" cx={point.x} cy={y(point.value)} r="13" />
          {active && <circle cx={point.x} cy={y(point.value)} r="9" fill="none" stroke="var(--ea-teal)" strokeOpacity="0.4" strokeWidth="1.5" />}
          <SystemMarker meta={meta} x={point.x} y={y(point.value)} radius={active ? 5.2 : 3} />
          <title>{meta.name} · {point.metric.label} = {fmt(point.value, 4)}</title>{active && <text className="ea-point-value" x={point.x + (point.x === x0 ? 10 : point.x === x1 ? -10 : 0)} y={y(point.value) - 15} textAnchor={point.x === x0 ? 'start' : point.x === x1 ? 'end' : 'middle'}>{fmt(point.value, 4)}</text>}
        </g>)}
      </g>;
    })}
    <MeasurementMarker inspection={inspection} /><text className="ea-axis-caption" x="554" y="434" textAnchor="middle">ค่าคะแนนจริง 0–1 · ทุกแกนใช้สเกลเดียวกัน · ค่าสูงอยู่ด้านบน</text>
  </svg></div>;
}

function PairedChart({ data, metric, selected, onSelect, inspection, reduced }) {
  const pairs = pairedChanges(data, metric.id);
  if (!pairs.length) return <NoMeasurements>ยังไม่มีผล Baseline หรือ H2L ของมาตรวัดนี้</NoMeasurements>;
  const { x0, xSpan, rowTop, rowStep, width } = ATLAS_GEOMETRY.paired;
  const bottom = 80 + pairs.length * rowStep;
  const x = (value) => x0 + value * xSpan;
  return <div className="ea-scroll"><svg className="ea-svg" viewBox={`0 0 ${width} ${bottom + 85}`} role="group" aria-label={`ผลต่าง ${metric.label} ของ Baseline และ H2L ในแต่ละตระกูล`}>
    <title>Paired dumbbell · {metric.label}</title><AtlasDefs id="paired" x1={x0} x2={x0 + xSpan} /><Grid x2={768} y1={55} y2={bottom} vertical />
    <text className="ea-axis-label" x="915" y="33" textAnchor="end">H2L − Baseline</text>
    {pairs.map((pair, index) => {
      const y = rowTop + index * rowStep;
      const pct = isRecorded(pair.before) && pair.before !== 0 && isRecorded(pair.delta) ? (pair.delta / pair.before) * 100 : null;
      const dir = pair.delta === null ? 'unknown' : pair.delta > 0 ? 'up' : pair.delta < 0 ? 'down' : 'flat';
      const active = selected === pair.baseline || selected === pair.enhanced || selected === pair.expansion;
      const hasSpan = pair.before !== null && pair.after !== null && Math.abs(x(pair.after) - x(pair.before)) >= 1;
      const connectorStroke = dir === 'down' ? 'var(--ea-amber)' : pair.color;
      return <Motion.g key={pair.family} className={`ea-paired-row${active ? ' is-selected' : ''}`} role="button" tabIndex="0" aria-label={`${pair.family}: Baseline ${fmt(pair.before)}, H2L ${fmt(pair.after)}, ผลต่าง ${fmt(pair.delta)}${pct !== null ? `, ${formatPct({ deltaPct: pct })}` : ''}`} onClick={() => onSelect(pair.after === null ? pair.baseline : pair.enhanced)} onKeyDown={activate(() => onSelect(pair.after === null ? pair.baseline : pair.enhanced))} initial={reduced ? false : { opacity: 0, x: -12 }} animate={{ opacity: active ? 1 : 0.84, x: 0 }} transition={{ duration: reduced ? 0 : 0.38, delay: reduced ? 0 : index * 0.06, ease: 'easeOut' }}>
        {active && <rect className="ea-row-highlight" x="20" y={y - 35} width="950" height="72" rx="10" style={{ '--ea-line-color': pair.color }} />}
        <rect className="ea-hit-target" x="20" y={y - 35} width="950" height="73" rx="8" /><text className="ea-row-label" x="145" y={y + 5} textAnchor="end">{pair.family}</text>
        {hasSpan && <Motion.line x1={x(pair.before)} x2={x(pair.after)} y1={y} y2={y} stroke={connectorStroke} strokeOpacity={active ? 0.95 : 0.72} strokeWidth={active ? 6 : 4.5} strokeLinecap="round" filter={active ? 'url(#ea-glow-paired)' : undefined} initial={reduced ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: reduced ? 0 : 0.42, delay: reduced ? 0 : 0.08 + index * 0.06, ease: 'easeOut' }} />}
        {pair.before !== null && <g><circle cx={x(pair.before)} cy={y} r="7" stroke={pair.color} fill="var(--ea-stage)" strokeWidth="2.5" /><text className="ea-value-muted" x={x(pair.before)} y={y - 16} textAnchor="middle">{fmt(pair.before, 4)}</text></g>}
        {pair.after !== null && <g><circle cx={x(pair.after)} cy={y} r={active ? 8 : 7} fill={pair.color} filter="url(#ea-glow-paired)" /><text className="ea-point-value" x={x(pair.after)} y={y + 27} textAnchor="middle">{fmt(pair.after, 4)}</text></g>}
        <g className={`ea-delta-badge ea-dir-${dir}`} transform={`translate(915 ${y})`}>
          <rect x="-96" y="-14" width="96" height="28" rx="14" />
          <text textAnchor="middle" x="-48" y="5">{pair.delta === null ? '—' : formatSigned(pair.delta, 4)}</text>
        </g>
        {pct !== null && <text className={`ea-delta-pct ea-dir-${dir}`} x="915" y={y + 35} textAnchor="end">{formatPct({ deltaPct: pct })}</text>}
      </Motion.g>;
    })}<MeasurementMarker inspection={inspection} /><text className="ea-axis-caption" x="473" y={bottom + 67} textAnchor="middle">{metric.label} · คะแนนจริง 0–1 · วงกลมโปร่ง Baseline / วงกลมทึบ H2L</text>
  </svg></div>;
}

function DistributionChart({ data, metric, selected, onSelect, inspection, reduced }) {
  const rows = useMemo(() => data.systems.map((system) => {
    const summary = distributionSummary(data.cases.map((row) => row.values?.[system.id]?.[metric.id]));
    return { ...system, summary, mean: distributionMean(summary.values), density: distributionDensity(summary) };
  }).filter((row) => row.summary.n), [data, metric.id]);
  if (!rows.length) return <NoMeasurements>Raincloud ต้องใช้ค่ารายเคสจาก artifact เดียวกัน จึงไม่ประมาณการกระจายจากค่าเฉลี่ยรวม</NoMeasurements>;
  const { x0, xSpan, rowTop, rowStep, width } = ATLAS_GEOMETRY.distribution;
  const x = (value) => x0 + value * xSpan;
  const bottom = 68 + rows.length * rowStep;
  return <div className="ea-scroll"><svg className="ea-svg" viewBox={`0 0 ${width} ${bottom + 68}`} role="group" aria-label={`การกระจาย ${metric.label} ของเคสที่บันทึกไว้ แสดงจุดรายเคส มัธยฐาน ค่าเฉลี่ย และควอไทล์`}>
    <title>Raincloud distribution · {metric.label}</title><AtlasDefs id="distribution" x1={x0} x2={930} /><Grid x1={x0} x2={930} y1={38} y2={bottom} vertical />
    {rows.map((row, index) => {
      const meta = atlasSystem(row.id);
      const summary = row.summary;
      const y = rowTop + index * rowStep;
      const density = row.density;
      const maxDensity = Math.max(...density.map((point) => point.density), 1);
      const kdeBase = y - 4;
      const path = density.length ? `M${x(0)},${kdeBase} ${density.map((point) => `L${x(point.x)},${kdeBase - point.density / maxDensity * 22}`).join(' ')} L${x(1)},${kdeBase} Z` : '';
      const active = row.id === selected;
      const medianPx = x(summary.median);
      const medianAnchor = medianPx < x0 + 34 ? 'start' : medianPx > 930 - 34 ? 'end' : 'middle';
      const medianLabelX = medianAnchor === 'start' ? Math.max(x0 + 4, medianPx) : medianAnchor === 'end' ? Math.min(926, medianPx) : medianPx;
      const activeDetail = `Q1–Q3 ${fmt(summary.q1)}–${fmt(summary.q3)}${isRecorded(row.mean) ? ` · mean ${fmt(row.mean, 4)}` : ''}`;
      return <Motion.g className={`ea-distribution-row${active ? ' is-selected' : ''}`} key={row.id} style={{ opacity: active ? 1 : 0.84 }} role="button" tabIndex="0" aria-label={`${meta.name}, ${summary.n} เคส, มัธยฐาน ${fmt(summary.median)}, ควอไทล์ ${fmt(summary.q1)} ถึง ${fmt(summary.q3)}`} onClick={() => onSelect(row.id)} onKeyDown={activate(() => onSelect(row.id))} initial={reduced ? false : { opacity: 0, y: 10 }} animate={{ opacity: active ? 1 : 0.84, y: 0 }} transition={{ duration: reduced ? 0 : 0.35, delay: reduced ? 0 : index * 0.04, ease: 'easeOut' }}>
        {active && <rect className="ea-row-highlight" x="10" y={y - 33} width="960" height="66" rx="10" style={{ '--ea-line-color': meta.color }} />}
        <rect className="ea-hit-target" x="10" y={y - 33} width="960" height="65" rx="8" /><text className="ea-row-label" x="190" y={y - 2} textAnchor="end">{meta.name}</text><text className="ea-value-muted" x="190" y={y + 16} textAnchor="end">n = {summary.n} · median {fmt(summary.median, 4)}</text>
        <path d={path} fill="url(#ea-grad-distribution)" fillOpacity={active ? 0.4 : 0.28} stroke={meta.color} strokeWidth={active ? 1.7 : 1.3} filter={active ? 'url(#ea-glow-distribution)' : undefined} />
        <line x1={x(summary.min)} x2={x(summary.max)} y1={y + 14} y2={y + 14} stroke={meta.color} strokeOpacity="0.8" />
        <rect x={x(summary.q1)} y={y + 7} width={Math.max(1, x(summary.q3) - x(summary.q1))} height="14" fill={meta.color} fillOpacity="0.55" rx="2" />
        {isRecorded(row.mean) && <g className="ea-mean-marker">
          <line x1={x(row.mean)} x2={x(row.mean)} y1={y + 5} y2={y + 23} stroke="var(--ea-amber)" strokeWidth="1.6" strokeDasharray="3 2" />
          <polygon points={`${x(row.mean)},${y + 10} ${x(row.mean) + 4},${y + 14} ${x(row.mean)},${y + 18} ${x(row.mean) - 4},${y + 14}`} fill="var(--ea-amber)" />
        </g>}
        <line x1={medianPx} x2={medianPx} y1={y + 5} y2={y + 23} stroke="var(--ea-text)" strokeWidth="2.2" />
        <text className="ea-point-value ea-dist-median" x={medianLabelX} y={y + 2} textAnchor={medianAnchor}>{fmt(summary.median, 4)}</text>
        {active && <g className="ea-iqr-pill" transform={`translate(926 ${y - 16})`}>
          <rect x={-(activeDetail.length * 6.4 + 16)} y="-11" width={activeDetail.length * 6.4 + 16} height="19" rx="9" fill="var(--ea-stage)" fillOpacity="0.92" stroke={meta.color} strokeOpacity="0.55" />
          <text className="ea-iqr-label" x="-8" y="2" textAnchor="end">{activeDetail}</text>
        </g>}
        {summary.values.map((value, pointIndex) => <circle key={pointIndex} cx={x(value)} cy={y + 29 + (pointIndex % 4) * 1.5} r={active ? 2 : 1.5} fill={meta.color} opacity="0.5"><title>{meta.name} · ค่ารายเคส {fmt(value, 4)}</title></circle>)}
      </Motion.g>;
    })}<MeasurementMarker inspection={inspection} /><text className="ea-axis-caption" x="575" y={bottom + 57} textAnchor="middle">{metric.label} · ค่ารายเคสจริง 0–1 · เส้นทึบ มัธยฐาน · เส้นประ ค่าเฉลี่ย</text>
  </svg></div>;
}

function FrontierChart({ data, metric, selected, onSelect, inspection, reduced }) {
  const points = data.systems.map((system) => ({ id: system.id, x: atlasValue(data, system.id, 'retrieval_time'), y: atlasValue(data, system.id, metric.id) })).filter((point) => point.x !== null && point.y !== null);
  if (!points.length) return <NoMeasurements>ต้องมีคะแนนคุณภาพและเวลาค้นคืนของระบบเดียวกันจาก artifact นี้ จึงจะเปรียบเทียบ trade-off ได้</NoMeasurements>;
  const frontier = paretoPoints(points);
  const frontierIds = new Set(frontier.map((point) => point.id));
  const maxTime = Math.max(...points.map((point) => point.x), 0.1) * 1.12;
  const { x0, x1, y0, xSpan, yBottom, ySpan, width, height } = ATLAS_GEOMETRY.frontier;
  const x = (value) => x0 + value / maxTime * xSpan;
  const y = (value) => yBottom - value * ySpan;
  const frontierPath = frontier.map((point, index) => `${index ? 'L' : 'M'}${x(point.x)},${y(point.y)}`).join(' ');
  const bestId = points.slice().sort((a, b) => b.y - a.y)[0]?.id;
  const labeledPoints = frontierLabelLayout(
    points.map((point) => {
      const meta = atlasSystem(point.id);
      const bestPrefix = point.id === bestId ? '★ ดีที่สุด · ' : '';
      return {
        ...point,
        labelText: `${bestPrefix}${meta.name} · ${fmt(point.y)} / ${fmt(point.x, 2)} s`,
      };
    }),
    { selected, bestId, maxTime, geometry: { x0, x1, y0, y1: yBottom, xSpan, ySpan }, frontierIds },
  );
  const orderedLayout = labeledPoints.slice().sort((a, b) => Number(a.id === selected) - Number(b.id === selected));
  return <div className="ea-scroll"><svg className="ea-svg" viewBox={`0 0 ${width} ${height}`} role="group" aria-label={`${metric.label} เทียบเวลาค้นคืนวินาที เส้นขอบแสดงระบบที่ไม่ถูกระบบอื่นครอบงำด้านทั้งคุณภาพและเวลา`}>
    <title>Pareto frontier · {metric.label} × retrieval latency</title><AtlasDefs id="frontier" x1={x0} x2={x1} />
    <rect className="ea-quadrant" x={x0} y={70} width={x(maxTime * 0.4) - x0} height={y(0.7) - 70} rx="10" />
    <text className="ea-quadrant-label" x={x0 + 12} y={88}>มุมที่ต้องการ · คุณภาพสูง · เร็ว</text>
    <Grid x1={x0} x2={895} y1={70} y2={385} />
    {[0, 0.25, 0.5, 0.75, 1].map((ratio) => <g className="ea-grid" key={ratio}><line x1={x(maxTime * ratio)} x2={x(maxTime * ratio)} y1="70" y2="385" /><text x={x(maxTime * ratio)} y="415" textAnchor="middle">{fmt(maxTime * ratio, 2)}</text></g>)}
    <text className="ea-axis-label" x="105" y="38">{metric.label} ↑ คุณภาพสูง</text><text className="ea-frontier-hint" x="895" y="38" textAnchor="end">เป้าหมาย: ซ้ายบน</text>
    <path d={`${frontierPath} ${frontier.length ? `L${x(frontier.at(-1).x)},385 L${x(frontier[0].x)},385 Z` : ''}`} fill="url(#ea-frontier-shade)" stroke="none" />
    <Motion.path d={frontierPath} fill="none" stroke="var(--ea-teal)" strokeWidth="2.2" strokeDasharray="5 6" filter="url(#ea-glow-frontier)" initial={reduced ? false : { pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: reduced ? 0 : 0.5, ease: 'easeOut' }} />
    {orderedLayout.map((point, index) => {
      const meta = atlasSystem(point.id); const active = point.id === selected;
      const pillWidth = point.showActiveCallout ? Math.max(152, point.labelText.length * 7.2 + 18) : 0;
      const pillX = point.callout
        ? (point.callout.anchor === 'start' ? point.callout.x - 8 : point.callout.anchor === 'end' ? point.callout.x - pillWidth + 8 : point.callout.x - pillWidth / 2)
        : 0;
      const lineEndX = point.callout
        ? (point.callout.anchor === 'start' ? pillX + 10 : point.callout.anchor === 'end' ? pillX + pillWidth - 10 : point.callout.x)
        : point.px;
      return <Motion.g key={point.id} role="button" tabIndex="0" className="ea-scatter-point" onClick={() => onSelect(point.id)} onKeyDown={activate(() => onSelect(point.id))} aria-label={`${meta.name}: ${metric.label} ${fmt(point.y)}, เวลา ${fmt(point.x)} วินาที${frontierIds.has(point.id) ? ', อยู่บน Pareto frontier' : ''}`} initial={reduced ? false : { opacity: 0, scale: 0.7 }} animate={{ opacity: active ? 1 : 0.84, scale: 1 }} transition={{ duration: reduced ? 0 : 0.26, delay: reduced ? 0 : 0.04 + index * 0.015, ease: 'backOut' }} style={{ transformOrigin: `${point.px}px ${point.py}px` }}>
        <circle className="ea-hit-target" cx={point.px} cy={point.py} r="17" />{frontierIds.has(point.id) && <circle cx={point.px} cy={point.py} r={active ? 14 : 11} fill="none" stroke={meta.color} strokeOpacity="0.48" />}
        <SystemMarker meta={meta} x={point.px} y={point.py} radius={active ? 7 : 5} />
        {point.showValue && point.valuePos && <text className="ea-scatter-value" x={point.valuePos.x} y={point.valuePos.y} textAnchor={point.valuePos.anchor}>{fmt(point.y, 4)}</text>}
        {point.showBestBadge && !point.showActiveCallout && point.bestBadge && <text className="ea-best-badge" x={point.bestBadge.x} y={point.bestBadge.y} textAnchor={point.bestBadge.anchor}>★ ดีที่สุด</text>}
        {point.showActiveCallout && point.callout && <g className="ea-scatter-callout" pointerEvents="none">
          <line x1={point.px} x2={lineEndX} y1={point.py - (point.callout.y < point.py ? 10 : -10)} y2={point.callout.y + (point.callout.y < point.py ? 8 : -16)} stroke={meta.color} strokeOpacity="0.75" strokeWidth="1.3" />
          <rect x={pillX} y={point.callout.y - 16} width={pillWidth} height="24" rx="12" fill="var(--ea-stage)" fillOpacity="0.94" stroke={meta.color} strokeWidth="1.2" />
          <text className="ea-scatter-label" x={point.callout.x} y={point.callout.y} textAnchor={point.callout.anchor}>{point.labelText}</text>
        </g>}
        <title>{meta.name} · {metric.label} {fmt(point.y, 4)} · {fmt(point.x, 3)} วินาที</title>
      </Motion.g>;
    })}<MeasurementMarker inspection={inspection} /><text className="ea-axis-caption" x="500" y="458" textAnchor="middle">← ค้นคืนเร็วกว่า · เวลาเฉลี่ยต่อครั้ง (วินาที) · แกนเวลาเป็นเชิงเส้น</text>
  </svg></div>;
}

export default function AdvancedEvidenceAtlas({ data }) {
  const [view, setView] = useState('parallel');
  const [metricId, setMetricId] = useState('nDCG@10');
  const [systemId, setSystemId] = useState('h2l-hybrid');
  const [showValues, setShowValues] = useState(false);
  const [inspectionState, setInspection] = useState(null);
  const { reduced } = useAtlasMotion();
  const inspection = inspectionState?.view === view && inspectionState?.sourceMetric === metricId ? inspectionState : null;
  const quality = data.metrics.filter((metric) => metric.bounded);
  const { metric, metrics, inspectionPoints, bestByMetric } = useMemo(() => {
    const available = data.metrics.filter((entry) => entry.bounded);
    const metric = available.find((entry) => entry.id === metricId) || available.find((entry) => entry.id.startsWith('nDCG@')) || available[0];
    const metrics = atlasMetrics(data, metric?.id);
    const bestByMetric = Object.fromEntries(metrics.map((entry) => [entry.id, metricStats(data, entry.id).bestSystemId]));
    return {
      metric,
      metrics,
      bestByMetric,
      inspectionPoints: metric ? atlasInspectionPoints(data, view, metrics, metric) : [],
    };
  }, [data, view, metricId]);
  const requestedSystem = data.systems.some((system) => system.id === systemId) ? systemId : data.systems[0]?.id;
  const committed = view === 'paired' && atlasSystem(requestedSystem).expanded ? ATLAS_PAIRS.find((pair) => pair.expansion === requestedSystem)?.enhanced : requestedSystem;
  const selected = inspection?.systemId || committed;
  const readingMetric = data.metrics.find((entry) => entry.id === inspection?.metricId) || metric;
  const value = !readingMetric || !selected ? null
    : inspection?.caseId ? inspection.value : atlasValue(data, selected, readingMetric.id);
  const liveHover = Boolean(inspection && !inspection.pinned);
  const shownValue = useCountUp(value, { digits: 4, duration: 580, reduced: reduced || liveHover });
  if (!metric || !selected) return <NoMeasurements>artifact นี้ไม่มีค่าคุณภาพที่ใช้เปรียบเทียบได้</NoMeasurements>;
  const active = atlasSystem(selected);
  const aggregate = data.aggregates.find((row) => row.systemId === selected && row.metricId === readingMetric.id);
  const paired = pairedChanges(data, readingMetric.id).find((pair) => pair.family === active.family);
  const pairedPct = paired && isRecorded(paired.before) && paired.before !== 0 && isRecorded(paired.delta) ? (paired.delta / paired.before) * 100 : null;
  const selectedDistribution = distributionSummary(data.cases.map((row) => row.values?.[selected]?.[readingMetric.id]));
  const selectedMean = distributionMean(selectedDistribution.values);
  const selectedTime = atlasValue(data, selected, 'retrieval_time');
  const frontier = paretoPoints(data.systems.map((system) => ({ id: system.id, x: atlasValue(data, system.id, 'retrieval_time'), y: atlasValue(data, system.id, readingMetric.id) })));
  const overview = metricStats(data, readingMetric.id);
  const legendSystems = view === 'paired' ? data.systems.filter((system) => ATLAS_PAIRS.some((pair) => pair.baseline === system.id || pair.enhanced === system.id)) : data.systems;
  const onSelect = (id, selectedMetric) => { setInspection(null); setSystemId(id); if (selectedMetric) setMetricId(selectedMetric); };
  const reading = {
    parallel: { title: 'หนึ่งเส้นทาง · หลายมุมมองคุณภาพ', note: 'อ่านรูปแบบคะแนนแยกแต่ละแกน ไม่รวมความสูงหรือพื้นที่เป็นคะแนนเดียว เส้นขาดตรงช่องที่ไม่มีข้อมูล' },
    paired: { title: 'เห็นผลต่างของ H2L ในแต่ละกลยุทธ์', note: 'ระยะระหว่างจุดคือผลต่างของค่าเฉลี่ยที่บันทึกจริง เป็นการเปรียบเทียบเชิงพรรณนา ไม่ใช่ผลทดสอบนัยสำคัญ' },
    distribution: { title: 'มองให้ลึกกว่าค่าเฉลี่ย', note: 'จุดคือค่ารายเคส เส้นทึบคือมัธยฐาน เส้นประสีอำพันคือค่าเฉลี่ย กล่องคือควอไทล์ 25–75% รูปทรง KDE ปรับความสูงแยกแต่ละแถวเพื่อให้เห็นรูปร่าง จึงไม่ใช้ความสูงเทียบความหนาแน่นข้ามระบบ และไม่ใช่ช่วงความเชื่อมั่น' },
    frontier: { title: 'คุณภาพที่ได้ · เวลาที่ใช้', note: 'วงแหวนระบุระบบบน Pareto frontier: ไม่มีระบบอื่นที่เร็วกว่าโดยคุณภาพไม่ต่ำกว่า หรือคุณภาพสูงกว่าโดยไม่ช้ากว่า ไม่ได้หมายถึงนัยสำคัญทางสถิติ' },
  }[view];
  return <Motion.section className="ea-atlas" aria-labelledby="ea-title" {...(reduced ? {} : atlasReveal())}>
    <div className="ea-heading"><div><span className="ea-eyebrow">RETRIEVAL INTELLIGENCE / EVIDENCE ATLAS</span><h2 id="ea-title">อ่านหลักฐานให้เห็นภาพรวม</h2><p>สำรวจผลจริงแบบเชื่อมโยง · เลือกระบบหรือจุดข้อมูลเพื่ออ่านตัวเลข</p></div><div className="ea-recorded"><span />Recorded data only</div></div>
    <AtlasKpiCards cards={kpiCards(data, metrics, metric.id)} reduced={reduced} />
    <div className="ea-view-tabs" role="group" aria-label="กราฟวิเคราะห์ขั้นสูง">{VIEWS.map((entry) => <button type="button" key={entry.id} aria-pressed={view === entry.id} onClick={() => { setInspection(null); setView(entry.id); }}>{glyph(entry.icon)}<span>{entry.name}<small>{entry.english}</small></span></button>)}</div>
    <div className="ea-view-meta"><label>มาตรวัดที่สนใจ<select value={metric.id} onChange={(event) => { setInspection(null); setMetricId(event.target.value); }}>{quality.map((entry) => <option value={entry.id} key={entry.id}>{entry.label}</option>)}</select></label><span className="ea-meta-note">{glyph('database')}ค่าทุกช่องมาจาก artifact ที่บันทึกไว้ · ช่องว่างแสดง —</span></div>
    <div className="ea-body"><div className="ea-chart-stage"><div className="ea-chart-heading"><div><span className="ea-eyebrow">{VIEWS.find((entry) => entry.id === view).english}</span><h3>{reading.title}</h3></div><span className="ea-unit-chip">{view === 'parallel' ? 'ทุกแกน 0–1' : metric.label}</span></div>
      <div className="ea-inspection-toolbar"><span>{glyph('drag_pan')}ชี้หรือลากเพื่ออ่านค่าจุดที่ใกล้ที่สุด · คลิกเพื่อปักหมุด</span>{inspection && <button type="button" onClick={() => setInspection(null)}>{glyph('close')}{inspection.pinned ? 'เลิกปักหมุด' : 'ล้างค่าที่ชี้'}</button>}</div>
      <MeasurementInspector points={inspectionPoints} inspection={inspection} onInspect={(point) => setInspection(point ? { ...point, view, sourceMetric: metricId } : null)}>
      <AnimatePresence mode="wait" initial={false}>
        <Motion.div className="ea-view-panel" key={view} {...(reduced ? atlasReducedViewTransition : atlasViewTransition)}>
          {view === 'parallel' && <ParallelChart data={data} metrics={metrics} selected={selected} onSelect={onSelect} inspection={inspection} reduced={reduced} />}
          {view === 'paired' && <PairedChart data={data} metric={metric} selected={selected} onSelect={onSelect} inspection={inspection} reduced={reduced} />}
          {view === 'distribution' && <DistributionChart data={data} metric={metric} selected={selected} onSelect={onSelect} inspection={inspection} reduced={reduced} />}
          {view === 'frontier' && <FrontierChart data={data} metric={metric} selected={selected} onSelect={onSelect} inspection={inspection} reduced={reduced} />}
        </Motion.div>
      </AnimatePresence>
      </MeasurementInspector>
      <div className="ea-legend" aria-label="เลือกระบบเพื่อเน้นข้อมูล">{legendSystems.map((system) => { const meta = atlasSystem(system.id); return <button type="button" key={system.id} aria-pressed={system.id === selected} onClick={() => onSelect(system.id)} style={{ '--ea-line-color': meta.color }}><i className={meta.enhanced ? '' : meta.expanded ? 'ea-expansion' : 'ea-dashed'} /><span>{meta.name}</span></button>; })}</div>
    </div><aside className="ea-reading" aria-live="polite" aria-atomic="true"><span className="ea-eyebrow">{inspection?.pinned ? 'PINNED MEASUREMENT' : inspection ? 'LIVE MEASUREMENT' : 'SELECTED MEASUREMENT'}</span><div className="ea-reading-name" style={{ '--ea-line-color': active.color }}><i />{active.name}</div><h3>{readingMetric.label}</h3><div className="ea-big-number">{fmt(shownValue, 4)}<small>/ 1</small></div>
        {(view === 'paired' || view === 'parallel') && isRecorded(paired?.delta) && <div className={`ea-delta-pill ea-dir-${paired.delta > 0 ? 'up' : paired.delta < 0 ? 'down' : 'flat'}`} title="H2L − Baseline ของตระกูลนี้">
          {glyph(paired.delta > 0 ? 'trending_up' : paired.delta < 0 ? 'trending_down' : 'remove')}<strong>{formatSigned(paired.delta, 4)}</strong>{pairedPct !== null && <small>{formatPct({ deltaPct: pairedPct })}</small>}
        </div>}
        <div className="ea-value-bar" aria-hidden="true"><span style={{ width: `${Math.max(0, Math.min(1, value ?? 0)) * 100}%` }} /></div>
        <p className="ea-sample-size">{inspection?.caseId ? `ค่ารายเคส ${inspection.caseId} · จากข้อมูลที่บันทึกไว้` : `ค่าเฉลี่ยจาก ${aggregate?.n ?? 'ไม่ระบุจำนวน'} รายการที่มีค่า`}</p><div className="ea-reading-rule" />{view === 'frontier' ? <dl><dt>เวลาเฉลี่ยต่อครั้ง</dt><dd>{fmt(selectedTime, 3)} s</dd><dt>Pareto frontier</dt><dd>{selectedTime === null || value === null ? 'ไม่มีคู่ข้อมูล' : frontier.some((point) => point.id === selected) ? 'อยู่บน frontier' : 'มีระบบอื่นครอบงำ'}</dd><dt>มิติที่เปรียบเทียบ</dt><dd>คุณภาพ / เวลา</dd></dl> : view === 'distribution' ? <dl><dt>เคสที่มีค่าบันทึก</dt><dd>{selectedDistribution.n}</dd><dt>มัธยฐาน / เฉลี่ย</dt><dd>{fmt(selectedDistribution.median, 4)} / {fmt(selectedMean, 4)}</dd><dt>ควอไทล์ 25–75%</dt><dd>{fmt(selectedDistribution.q1)} – {fmt(selectedDistribution.q3)}</dd></dl> : <dl><dt>Baseline ของตระกูล</dt><dd>{fmt(paired?.before, 4)}</dd><dt>H2L ของตระกูล</dt><dd>{fmt(paired?.after, 4)}</dd><dt>H2L − Baseline</dt><dd className={paired?.delta > 0 ? 'ea-positive' : paired?.delta < 0 ? 'ea-negative' : ''}>{formatSigned(paired?.delta, 4)}</dd></dl>}{overview.n > 0 && <div className="ea-stat-row" aria-label="สถิติรวมของมาตรวัดนี้"><span><small>ค่าเฉลี่ยรวม</small>{fmt(overview.mean, 4)}</span><span><small>ระบบที่มีค่า</small>{overview.n} / {data.systems.length}</span><span><small>ช่วงที่บันทึก</small>{fmt(overview.min)} – {fmt(overview.max)}</span></div>}<p className="ea-metric-description">{readingMetric.description}</p><p className="ea-reading-caution">เป็นมาตรวัดการค้นคืนเอกสาร ไม่ใช่คะแนนสุขภาพจิตหรือผลวินิจฉัย</p></aside></div>
    <div className="ea-chart-explainer">{glyph('info')}<p>{reading.note}{view === 'distribution' && ' หากเคสเดียวมีหลายรายการ ใช้ค่าเฉลี่ยรายเคสตามสัญญาข้อมูลของ artifact'}</p></div>
    <div className="ea-values-toolbar"><span>ประยาว ○ Baseline · ประจุด ◇ Query expansion · ทึบ ● H2L</span><button type="button" aria-expanded={showValues} onClick={() => setShowValues(!showValues)}>{glyph(showValues ? 'expand_less' : 'table_chart')}{showValues ? 'ซ่อนตารางตัวเลข' : 'ดูค่าจริงทุกระบบ'}</button></div>
    {showValues && <div className="ea-values"><table><caption>ค่าจริงจาก artifact · {metric.label} · ช่องที่ไม่มีข้อมูลแสดงเป็น — · Δ เทียบ Baseline ของตระกูล (QE และ H2L)</caption><thead><tr><th scope="col">ระบบ</th>{metrics.map((entry) => <th scope="col" key={entry.id}>{entry.label}</th>)}<th scope="col">Δ เทียบ Baseline</th></tr></thead><tbody>{data.systems.map((system) => { const sysDelta = deltaForSystem(data, system.id, metric.id); return <tr key={system.id} className={system.id === selected ? 'ea-row-selected' : undefined}><th scope="row"><button type="button" onClick={() => onSelect(system.id)} aria-pressed={system.id === selected}>{atlasSystem(system.id).name}</button></th>{metrics.map((entry) => { const best = bestByMetric[entry.id] === system.id; return <td key={entry.id} className={best ? 'ea-best' : undefined} title={best ? 'ค่าที่ดีที่สุดในมาตรวัดนี้' : undefined}>{fmt(atlasValue(data, system.id, entry.id), 4)}{best && <i className="ea-best-mark" aria-hidden="true">★</i>}</td>; })}<td className={`ea-cell-delta ${sysDelta > 0 ? 'ea-positive' : sysDelta < 0 ? 'ea-negative' : ''}`}>{formatSigned(sysDelta, 4)}</td></tr>; })}</tbody></table></div>}
  </Motion.section>;
}
