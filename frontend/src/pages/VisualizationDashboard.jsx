import { useEffect, useMemo, useState } from 'react';
import {
  Bar, BarChart, CartesianGrid, Cell, LabelList, PolarAngleAxis, PolarGrid,
  PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Scatter, ScatterChart,
  Tooltip, XAxis, YAxis,
} from 'recharts';
import {
  fetchVisualizationData, formatMetricValue, getMetricReading,
} from '../services/evaluationData';
import { detectorScore } from '../services/clinicalFinding.js';
import { currentCaseComparison, visualizationContext } from '../utils/visualizationContext.js';
import './VisualizationDashboard.css';
import ClinicalResearchDashboard from './ClinicalResearchDashboard.jsx';
import AdvancedEvidenceAtlas from '../visualizations/AdvancedEvidenceAtlas.jsx';
import CaseOutcomeExplorer from '../visualizations/CaseOutcomeExplorer.jsx';

const CHARTS = [
  { id: 'radar', icon: 'radar', label: 'Radar', detail: 'ภาพรวมหลายมิติ' },
  { id: 'heatmap', icon: 'grid_on', label: 'Heatmap', detail: 'ข้อมูลรายตัวอย่างทดสอบ' },
  { id: 'compare', icon: 'bar_chart', label: 'Comparison', detail: 'เปรียบเทียบค่าจริง' },
  { id: 'tradeoff', icon: 'scatter_plot', label: 'Quality × Latency', detail: 'คุณภาพและเวลาค้นคืน' },
];
const number = new Intl.NumberFormat('th-TH', { maximumFractionDigits: 4 });
const count = new Intl.NumberFormat('th-TH', { maximumFractionDigits: 0 });
const hasNumber = (value) => typeof value === 'number' && Number.isFinite(value);
const readParam = (key, fallback) => new URLSearchParams(window.location.search).get(key) || fallback;
const icon = (name) => <span className="material-symbols-outlined" aria-hidden="true">{name}</span>;
const systemName = (data, id) => data.systems.find((system) => system.id === id)?.name || id;
const valueFor = (data, systemId, metricId) => data.aggregates.find((row) => row.systemId === systemId && row.metricId === metricId);

// Source excerpts can contain exported table markup. Show readable text safely.
const excerptText = (value = '') => String(value)
  .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, '')
  .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, '')
  .replace(/<\/(?:tr|p|div|h[1-6])\s*>|<br\s*\/?>/gi, '\n')
  .replace(/<\/(?:td|th)\s*>/gi, ' · ')
  .replace(/<[^>]+>/g, '')
  .replace(/&nbsp;|&#160;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
  .replace(/^\s*#{1,6}\s+/gm, '').replace(/[ \t]+/g, ' ').replace(/\n\s*\n/g, '\n\n').trim();

function EmptyState({ title, children, action }) {
  return <div className="ve-empty">{icon('query_stats')}<h3>{title}</h3><p>{children}</p>{action}</div>;
}

function ChartTooltip({ active, payload, label, percent = false, units = {} }) {
  if (!active || !payload?.length) return null;
  return <div className="ve-tooltip"><strong>{label || payload[0]?.payload?.name || payload[0]?.payload?.label}</strong>{payload.map((entry, index) => (
    <div key={`${entry.dataKey}-${index}`}><span>{entry.name}</span><b>{hasNumber(entry.value) ? number.format(entry.value) : '—'}{units[entry.dataKey] || (percent ? '%' : '')}</b></div>
  ))}</div>;
}

function CaseAxisTick({ x, y, payload }) {
  const fullLabel = String(payload?.value ?? '');
  const label = fullLabel.length > 12 ? `${fullLabel.slice(0, 6)}…${fullLabel.slice(-5)}` : fullLabel;
  return <g><title>{fullLabel}</title><text x={x} y={y} dy={4} textAnchor="end" fill="var(--ve-text)" fontSize={12}>{label}</text></g>;
}

function DataTable({ rows, valueLabel = 'ค่าที่บันทึก', onSelect, selected }) {
  return <div className="ve-table-wrap"><table className="ve-table"><caption className="sr-only">ค่าตัวเลขเดียวกับที่แสดงในกราฟ</caption><thead><tr><th scope="col">ระบบ / รายการ</th><th scope="col">{valueLabel}</th><th scope="col">จำนวนที่บันทึก</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id} className={selected === row.id ? 've-selected-row' : ''}><th scope="row">{onSelect ? <button type="button" className="ve-table-action" aria-pressed={selected === row.id} onClick={() => onSelect(row.id)}>{row.name}{selected === row.id && icon('arrow_back')}</button> : row.name}{row.detail && <span className="ve-row-detail">{row.detail}</span>}</th><td>{row.display}</td><td>{hasNumber(row.n) ? count.format(row.n) : '—'}</td></tr>)}</tbody></table></div>;
}

function CurrentCasePair({ result }) {
  const [measure, setMeasure] = useState('documents');
  const comparison = currentCaseComparison(result);
  if (!comparison) return <div className="ve-notice ve-case-pair-note"><strong>Current Case Comparison</strong><p>ผลการประเมินครั้งนี้ยังไม่มีผลค้นคืนทั้ง Baseline และ H2L สำหรับเคสเดียวกัน จึงแสดงเฉพาะค่าของวิธีที่ประมวลผลจริงด้านล่าง</p></div>;
  const unit = measure === 'documents' ? 'เอกสารที่ค้นคืน (รายการ)' : 'เวลาค้นคืน (มิลลิวินาที)';
  return <section className="ve-panel ve-chart-panel ve-case-pair" aria-labelledby="ve-current-pair-title">
    <div className="ve-panel-heading"><div><span className="ve-eyebrow">PAIRED RUNTIME RESULTS</span><h2 id="ve-current-pair-title">Baseline vs H2L · {comparison.family || 'Current Family'}</h2><p className="ve-section-description">ผลค้นคืนของเคสที่ประเมินครั้งนี้ · {comparison.topK !== null ? `Top ${count.format(comparison.topK)}` : 'ตามค่าที่ร้องขอ'}</p></div><label className="ve-field">ค่าที่ต้องการเปรียบเทียบ<select value={measure} onChange={(event) => setMeasure(event.target.value)}><option value="documents">จำนวนเอกสารที่ค้นคืน</option><option value="time">เวลาค้นคืน</option></select></label></div>
    {comparison.rows.some((row) => hasNumber(row[measure])) ? <div className="ve-chart" role="img" aria-label={`${unit} ของ Baseline และ H2L จากการประเมินเคสครั้งนี้`}><ResponsiveContainer width="100%" height={190}><BarChart data={comparison.rows.filter((row) => hasNumber(row[measure]))} layout="vertical" margin={{ top: 8, right: 72, bottom: 24, left: 0 }}><CartesianGrid stroke="var(--ve-grid)" horizontal={false} /><XAxis type="number" domain={[0, 'auto']} allowDecimals={measure !== 'documents'} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} /><YAxis type="category" dataKey="name" width={80} tick={{ fill: 'var(--ve-text)', fontSize: 12 }} /><Tooltip content={<ChartTooltip units={{ [measure]: measure === 'documents' ? ' รายการ' : ' มิลลิวินาที' }} />} cursor={{ fill: 'var(--ve-soft)' }} /><Bar dataKey={measure} name={unit} isAnimationActive={false} radius={[0, 3, 3, 0]}>{comparison.rows.filter((row) => hasNumber(row[measure])).map((row) => <Cell key={row.id} fill={row.name === 'H2L' ? 'var(--ve-series-a)' : 'var(--ve-series-b)'} />)}<LabelList dataKey={measure} position="right" formatter={(value) => number.format(value)} fill="var(--ve-text)" fontSize={12} /></Bar></BarChart></ResponsiveContainer><p className="ve-axis-caption">{unit}</p></div> : <p className="ve-notice">ยังไม่มีค่าที่ใช้เปรียบเทียบได้ในผลการประเมินครั้งนี้</p>}
    <div className="ve-table-wrap"><table className="ve-table"><caption className="sr-only">ผลค้นคืนจริงของ Baseline และ H2L สำหรับเคสปัจจุบัน</caption><thead><tr><th scope="col">ระบบ</th><th scope="col">เอกสาร (รายการ)</th><th scope="col">เวลา (มิลลิวินาที)</th></tr></thead><tbody>{comparison.rows.map((row) => <tr key={row.id}><th scope="row">{row.name}<span className="ve-row-detail">{row.detail}{!row.available ? ' · ไม่มีผลที่สำเร็จ' : ''}</span></th><td>{hasNumber(row.documents) ? count.format(row.documents) : '—'}</td><td>{hasNumber(row.time) ? number.format(row.time) : '—'}</td></tr>)}</tbody></table></div>
    <p className="ve-chart-note ve-case-interpretation">จำนวนเอกสารแสดงปริมาณผลค้นคืน และเวลาแสดงความเร็วของการประมวลผลครั้งนี้ ค่าทั้งสองยังไม่บอกความถูกต้องของเอกสาร เนื่องจากยังไม่มีการให้คะแนนความเกี่ยวข้องโดยผู้ประเมินสำหรับเคสนี้ จึงยังคำนวณ Precision, Recall, F1, MAP, MRR และ nDCG ไม่ได้</p>
  </section>;
}

function RelevanceProvenance({ source, selected }) {
  const relevance = source.relevance || {};
  const selectedArtifact = relevance.strategySourceMapping?.[selected];
  const hashReading = (match) => match === true ? 'ตรงกับไฟล์ที่ตรวจสอบ' : match === false ? 'ไม่ตรงกับไฟล์ที่ตรวจสอบ' : 'ไม่มีผลตรวจสอบไฟล์';
  const gradeLabels = { not_relevant: 'ไม่เกี่ยวข้อง', partially_relevant: 'เกี่ยวข้องบางส่วน', highly_relevant: 'เกี่ยวข้องมาก' };
  return <dl>
    <dt>ผลสรุป</dt><dd>{source.path || 'ไม่ระบุ'}</dd>
    <dt>ผลรายตัวอย่างทดสอบ</dt><dd>{source.casesPath || 'ไม่มีข้อมูลรายเคส'}</dd>
    <dt>รูปแบบการประเมิน</dt><dd>{relevance.artifactKind === 'rescored_recorded_rankings' ? 'คำนวณคะแนนใหม่จากอันดับค้นคืนเดิมที่บันทึกไว้ · ไม่ใช่การค้นคืนใหม่ด้วยระบบปัจจุบัน' : relevance.artifactKind === 'evaluation_run' ? 'ผลการรันประเมินที่บันทึกไว้ ต้องอ่านร่วมกับรุ่นข้อมูลต้นทาง' : 'ไม่ระบุรูปแบบการรันในข้อมูลต้นทาง'}</dd>
    <dt>เวลาจากบันทึก</dt><dd>{source.timestamp && !Number.isNaN(Date.parse(source.timestamp)) ? new Intl.DateTimeFormat('th-TH', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(source.timestamp)) : 'ไม่ระบุเวลาในข้อมูลต้นทาง'}</dd>
    <dt>แหล่งประเด็นปัญหา</dt><dd>{source.problemSource === 'detected' ? 'ประเด็นที่ระบบตรวจพบ (detected)' : source.problemSource || 'ไม่ระบุ'}</dd>
    <dt>วิธีตัดสินความเกี่ยวข้อง</dt><dd>{relevance.method === 'automated_keyword_matching' ? 'การจับคู่คำอัตโนมัติ (automated keyword matching)' : relevance.method || 'ไม่ระบุ'}</dd>
    <dt>ชุดตัดสินความเกี่ยวข้อง</dt><dd>{relevance.qrelsPath || 'ไม่ระบุ qrels'}</dd>
    <dt>หน่วยการตัดสิน</dt><dd>{relevance.evaluationUnit || 'ไม่ระบุ'}{hasNumber(relevance.numCorpusChunks) ? ` · ${count.format(relevance.numCorpusChunks)} chunks ในคลังอ้างอิง` : ''}</dd>
    <dt>ระดับ relevance ในต้นทาง</dt><dd>{Object.keys(relevance.judgmentScale || {}).length ? Object.entries(relevance.judgmentScale).map(([grade, meaning]) => `${grade} = ${gradeLabels[meaning] || meaning}`).join(' · ') : 'ไม่ระบุ'}{hasNumber(relevance.relevantThreshold) ? ` · ถือว่าเกี่ยวข้องเมื่อระดับ ≥ ${relevance.relevantThreshold}` : ''}</dd>
    <dt>ขอบเขตตัวหาร</dt><dd>{source.denominatorSources?.join(', ') || 'ไม่ระบุ'}</dd>
    {source.metricContract?.precisionDenominator && <><dt>ตัวหาร Precision ตาม evaluator</dt><dd>{source.metricContract.precisionDenominator === 'min(k, returned_document_count)' ? 'min(k, จำนวนเอกสารที่ค้นคืนจริง)' : source.metricContract.precisionDenominator}</dd></>}
    <dt>การทบทวนโดยมนุษย์อิสระ</dt><dd>{relevance.independentHumanReview === true ? 'ต้นทางรายงานว่ามีการทบทวนอิสระ ต้องอ่านขอบเขตในเอกสารอ้างอิง' : relevance.independentHumanReview === false ? 'ต้นทางระบุว่าไม่มีการทบทวนโดยมนุษย์อิสระ' : 'ไม่มีบันทึกยืนยันการทบทวนโดยมนุษย์อิสระ'}</dd>
    {selectedArtifact && <><dt>อันดับค้นคืนของระบบที่เลือกมาจาก</dt><dd>{selectedArtifact}</dd></>}
    {relevance.note && <><dt>หมายเหตุของ qrels</dt><dd>{relevance.note}</dd></>}
    {relevance.qrelsHash && <><dt>SHA-256 ของ qrels</dt><dd>{relevance.qrelsHash} · {hashReading(relevance.hashMatch)}</dd></>}
    {relevance.hashMatch === false && relevance.actualQrelsHash && <><dt>SHA-256 ของ qrels ที่พบปัจจุบัน</dt><dd>{relevance.actualQrelsHash}</dd></>}
    {Object.keys(relevance.sourceArtifacts || {}).length > 0 && <><dt>ไฟล์อันดับค้นคืนต้นทาง</dt><dd>{Object.entries(relevance.sourceArtifacts).map(([path, hash]) => <div key={path}>{path} · {hashReading(relevance.sourceHashMatches?.[path])}<br />SHA-256: {hash}</div>)}</dd></>}
    {source.taxonomyHash && <><dt>SHA-256 ของ taxonomy</dt><dd>{source.taxonomyHash} · {hashReading(source.freshness?.taxonomy_hash_match)}</dd></>}
    {source.groundTruthHash && <><dt>SHA-256 ของ ground truth</dt><dd>{source.groundTruthHash} · {hashReading(source.freshness?.ground_truth_hash_match)}</dd></>}
    {relevance.groundTruthCodeConflicts?.length > 0 && <><dt>รหัส ground truth ที่ต้องทบทวน</dt><dd>{relevance.groundTruthCodeConflicts.map((row, index) => <div key={`${row.caseId}-${row.code}-${index}`}>{row.caseId || 'ไม่ระบุเคส'} · {row.code || 'ไม่ระบุรหัส'}: บันทึกเดิม {row.recordedLabel || 'ไม่ระบุ'} · หมวดปัจจุบัน {row.currentLabel || 'ไม่ระบุ'}<br />{row.status === 'requires_expert_adjudication_before_current_taxonomy_benchmark' ? 'ต้องให้ผู้เชี่ยวชาญ adjudicate ก่อนประเมินด้วย taxonomy ปัจจุบัน' : row.status || 'ไม่มีบันทึกสถานะการทบทวน'}</div>)}</dd></>}
  </dl>;
}

function LegacyReportDisclosure() {
  const [expanded, setExpanded] = useState(false);
  return <details className="ve-provenance ve-legacy-report" onToggle={(event) => setExpanded(event.currentTarget.open)}>
    <summary>{icon('description')}รายงานฉบับเต็มและไฟล์ดาวน์โหลด<span>เปิดเมื่อจำเป็น</span>{icon('expand_more')}</summary>
    {expanded && <div><ClinicalResearchDashboard /></div>}
  </details>;
}

function CaseView({ result }) {
  const [measure, setMeasure] = useState('retrieval');
  const [rowSelection, setRowSelection] = useState(null);
  if (!result) return <EmptyState title="No Current Assessment" action={<a className="ve-button ve-primary-button" href="#/analysis">ไปที่หน้าประเมินเคส {icon('arrow_forward')}</a>}>เริ่มประเมินเคสในหน้า Analysis แล้วกลับมาดูผลของการประเมินครั้งนั้นในหน้านี้</EmptyState>;
  const problems = Array.isArray(result.problems) ? result.problems : [];
  const documents = Array.isArray(result.retrieved_docs) ? result.retrieved_docs : [];
  const values = measure === 'retrieval'
    ? documents.map((doc, index) => ({ id: String(doc.id ?? index), name: `อันดับ ${doc.rank ?? index + 1}`, detail: doc.title || doc.source, value: doc.h2l_final_score ?? doc.score, n: null }))
    : measure === 'detection'
      ? problems.map((problem, index) => ({ id: `${problem.code}-${index}`, name: problem.code, detail: problem.category || problem.details, value: detectorScore(problem), n: null }))
      : Object.entries(result.phase_timings_ms || result.detection_flow?.phase_timings_ms || {}).map(([id, value]) => ({ id, name: id, detail: 'ระยะเวลาของขั้นตอนจาก runtime', value, n: null }));
  const focused = rowSelection?.measure === measure ? values.find((row) => row.id === rowSelection.id) : null;
  const focusedDocument = measure === 'retrieval' && focused ? documents[values.indexOf(focused)] : null;
  const chartValues = values.filter((row) => hasNumber(row.value));
  const unit = measure === 'timing' ? 'มิลลิวินาที' : 'คะแนนของระบบ';
  const readings = {
    retrieval: 'คะแนนสูงหมายถึงระบบจัดเอกสารไว้ในอันดับที่เกี่ยวข้องมากกว่าสำหรับการค้นครั้งนี้ ใช้เปรียบเทียบภายในวิธีค้นเดียวกัน แต่ละวิธีอาจมีสเกลคะแนนต่างกัน จึงไม่ใช้คะแนนนี้ตัดสินว่า Baseline หรือ H2L ถูกต้องกว่า',
    detection: 'ค่าที่ตัวตรวจจับส่งกลับในช่วง 0–1 ใช้ประกอบการตรวจสอบว่ารหัสที่พบสอดคล้องกับข้อความหรือไม่ ค่านี้ยังไม่ใช่ความน่าจะเป็นที่ผ่านการสอบเทียบ และใช้แทนคะแนนแบบประเมินมาตรฐานไม่ได้',
    timing: 'เวลาที่ระบบบันทึกในแต่ละขั้นตอน หน่วยมิลลิวินาที แถว total คือเวลารวม จึงไม่ควรนำมาบวกซ้ำกับขั้นตอนย่อย',
  };
  return <div className="ve-case-view">
    <div className="ve-source-line">{icon('article')}<span>เคสที่ประเมินครั้งล่าสุด <strong>{result.case_id}</strong> · {result.effective_strategy || result.mode} {result.served_from_cache ? '· ผลที่ระบบส่งกลับจาก cache' : '· ผลจาก runtime'}</span></div>
    {result.degradation_reason && <p className="ve-notice" role="status">{result.degradation_reason}</p>}
    <div className="ve-stats ve-case-stats"><div><span>ประเด็นที่ระบบพบ</span><strong>{count.format(problems.length)}<small>รายการ</small></strong></div><div><span>เอกสารที่ค้นคืน</span><strong>{count.format(documents.length)}<small>รายการ</small></strong></div><div><span>เวลาประมวลผล</span><strong>{hasNumber(result.execution_time) ? number.format(result.execution_time) : '—'}<small>วินาที</small></strong></div></div>
    <CurrentCasePair result={result} />
    <div className="ve-workspace">
      <section className="ve-panel ve-chart-panel"><div className="ve-panel-heading"><div><span className="ve-eyebrow">CURRENT CASE</span><h2>Assessment Measurements</h2></div><label className="ve-field">มาตรวัด<select value={measure} onChange={(event) => setMeasure(event.target.value)}><option value="retrieval">คะแนนจัดอันดับเอกสาร</option><option value="detection">ค่าจากตัวตรวจจับประเด็น</option><option value="timing">เวลาประมวลผลแต่ละขั้นตอน</option></select></label></div>
        {chartValues.length ? <div className="ve-chart" role="img" aria-label={`กราฟ ${unit} จากผลเคสปัจจุบัน รหัสยาวบนแกนแสดงแบบย่อ รหัสเต็มและค่าที่บันทึกอยู่ในตารางด้านล่าง`}><ResponsiveContainer width="100%" height={Math.max(290, chartValues.length * 38)}><BarChart data={chartValues} onMouseMove={(state) => { const row = state.activePayload?.[0]?.payload; if (row) setRowSelection({ measure, id: row.id }); }} layout="vertical" margin={{ top: 12, right: 60, bottom: 20, left: 0 }}><CartesianGrid stroke="var(--ve-grid)" horizontal={false} /><XAxis type="number" domain={measure === 'detection' ? [0, 1] : measure === 'timing' ? [0, 'auto'] : ['auto', 'auto']} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} /><YAxis type="category" dataKey="name" width={96} tick={<CaseAxisTick />} /><Tooltip content={<ChartTooltip units={{ value: measure === 'timing' ? ' มิลลิวินาที' : '' }} />} cursor={{ fill: 'var(--ve-soft)' }} /><Bar dataKey="value" name={unit} fill="var(--ve-series-a)" isAnimationActive={false} radius={[0, 3, 3, 0]}><LabelList dataKey="value" position="right" formatter={(value) => number.format(value)} fill="var(--ve-text)" fontSize={12} /></Bar></BarChart></ResponsiveContainer><p className="ve-axis-caption">{unit} · รหัสยาวบนแกนแสดงแบบย่อ อ่านรหัสเต็มในตารางด้านล่าง</p></div> : <EmptyState title="Measurement Not Available">ผลเคสไม่ได้ส่งค่าตัวเลขของรายการนี้มา</EmptyState>}
        <p className="ve-chart-note">ชี้หรือลากผ่านกราฟเพื่ออ่านค่า · กดรายการในตารางเพื่อเปิดรายละเอียด</p><DataTable rows={values.map((row) => ({ ...row, display: hasNumber(row.value) ? number.format(row.value) : '—' }))} valueLabel={unit} selected={focused?.id} onSelect={(id) => setRowSelection({ measure, id })} />
      </section>
      <aside className="ve-reading"><span className="ve-eyebrow">CASE MEASUREMENT</span>{focused && <div className="ve-case-inspection"><p className="ve-reading-system">{focused.name}</p><div className="ve-main-value">{hasNumber(focused.value) ? number.format(focused.value) : '—'}</div><span>{unit}</span><h3>{focused.detail}</h3>{focusedDocument && <details open key={focused.id}><summary>รายละเอียดเอกสารนี้</summary><p>{excerptText(focusedDocument.text || focusedDocument.content || focusedDocument.snippet) || 'ไม่มีข้อความเอกสารในผลตอบกลับ'}</p><small>{focusedDocument.source || focusedDocument.source_file}{focusedDocument.page ? ` · หน้า ${focusedDocument.page}` : ''}</small></details>}</div>}<h2>อ่านผลของเคสนี้</h2><p>{readings[measure]}</p><div className="ve-reading-divider" /><h3>Standardized Measures</h3><p>ยังไม่มีคะแนนจากแบบวัดมาตรฐานที่เก็บคำตอบรายข้อในผลเคสนี้ จึงไม่แสดงคะแนนหรือระดับอาการแทนข้อมูลที่ยังไม่ได้ประเมิน</p><h3>Reference Judgments</h3><p>ผลครั้งนี้ยังไม่มีผู้ประเมินระบุว่าเอกสารใดเกี่ยวข้องหรือรหัสใดถูกต้อง จึงยังคำนวณคะแนนคุณภาพเทียบคำตอบอ้างอิงของเคสนี้ไม่ได้</p><a className="ve-button" href="#/keywords">เปิดเหตุผลจากข้อความเคส {icon('arrow_forward')}</a><span className="ve-source-label">แหล่งข้อมูล: ผลตอบกลับการประเมินเคสครั้งล่าสุด</span></aside>
    </div>
  </div>;
}

function RadarView({ data, selectedSystems, selectedMetric, percent, onRead }) {
  const metricGroups = ['MAP', 'MRR', 'nDCG@', 'P@', 'R@', 'F1@'];
  const selectedCutoff = selectedMetric.id.split('@')[1];
  const metrics = metricGroups.map((prefix) => {
    const family = data.metrics.filter((metric) => metric.bounded && (metric.id === prefix || metric.id.startsWith(prefix)));
    return family.find((metric) => metric.id === selectedMetric.id)
      || family.find((metric) => selectedCutoff && metric.id === `${prefix}${selectedCutoff}`)
      || family.sort((a, b) => (Number(b.id.split('@')[1]) || 0) - (Number(a.id.split('@')[1]) || 0))[0];
  }).filter(Boolean);
  if (!selectedMetric.bounded) return <EmptyState title="Radar Requires Bounded Metrics">เวลามีหน่วยต่างจากคะแนน เลือกกราฟเปรียบเทียบเพื่ออ่านเวลา หรือเลือกมาตรวัดคุณภาพเพื่อดู Radar</EmptyState>;
  const available = metrics.filter((metric) => selectedSystems.every((id) => hasNumber(valueFor(data, id, metric.id)?.value)));
  const rows = available.map((metric) => ({ name: metric.label, metricId: metric.id, ...Object.fromEntries(selectedSystems.map((id) => [id, valueFor(data, id, metric.id).value * (percent ? 100 : 1)])) }));
  if (available.length < 3) return <EmptyState title="Insufficient Radar Measurements">ต้องมีอย่างน้อย 3 มาตรวัดในช่วง 0–1 ที่บันทึกครบทั้งสองระบบ เลือกกราฟเปรียบเทียบเพื่ออ่านค่าที่มีอยู่</EmptyState>;
  return <><div className="ve-chart ve-radar" role="img" aria-label="Radar แสดงค่าหลายมาตรวัดของระบบที่เลือก ค่าจริงอยู่ในตารางใต้กราฟ"><ResponsiveContainer width="100%" height={350}><RadarChart data={rows} onMouseMove={(state) => { const row = state.activePayload?.[0]?.payload; if (row) onRead({ systemId: selectedSystems[0], metricId: row.metricId }); }} outerRadius="66%" margin={{ top: 20, right: 30, bottom: 20, left: 30 }}><PolarGrid stroke="var(--ve-grid)" /><PolarAngleAxis dataKey="name" tick={{ fill: 'var(--ve-text)', fontSize: 12 }} /><PolarRadiusAxis domain={[0, percent ? 100 : 1]} tickCount={5} axisLine={false} tick={{ fill: 'var(--ve-muted)', fontSize: 11 }} /><Tooltip content={<ChartTooltip percent={percent} />} />{selectedSystems.map((id, index) => <Radar key={id} name={systemName(data, id)} dataKey={id} stroke={`var(--ve-series-${index ? 'b' : 'a'})`} fill={`var(--ve-series-${index ? 'b' : 'a'})`} fillOpacity={0.08} strokeWidth={2} strokeDasharray={index ? '6 4' : undefined} dot={{ r: 3 }} isAnimationActive={false} />)}</RadarChart></ResponsiveContainer></div><p className="ve-chart-note">Radar แสดงหลายมาตรวัด · แผงอ่านค่าแสดง {selectedMetric.label} ที่เลือก · ทุกแกนใช้ช่วงเดียวกัน {percent ? '0–100 (ค่าดิบ × 100)' : '0–1'} · ดูรูปแบบรายมาตรวัด ไม่รวมพื้นที่เป็นคะแนนสุขภาพหรือคะแนนรวม{available.length < metrics.length ? ` · ละ ${metrics.length - available.length} มาตรวัดที่ข้อมูลไม่ครบ` : ''}</p><div className="ve-table-wrap"><table className="ve-table"><caption className="sr-only">ค่าจริงในกราฟ Radar</caption><thead><tr><th scope="col">มาตรวัด</th>{selectedSystems.map((id) => <th key={id} scope="col">{systemName(data, id)}</th>)}</tr></thead><tbody>{available.map((metric) => <tr key={metric.id} className={metric.id === selectedMetric.id ? 've-selected-row' : ''}><th scope="row">{metric.label}</th>{selectedSystems.map((id) => <td key={id}>{number.format(valueFor(data, id, metric.id).value * (percent ? 100 : 1))}{percent ? '%' : ''}</td>)}</tr>)}</tbody></table></div></>;
}

function HeatmapView({ data, metric, selectedSystems, percent, onRead, selectedCase }) {
  const [page, setPage] = useState(0);
  const pageSize = 12;
  const totalPages = Math.ceil(data.cases.length / pageSize);
  const currentPage = Math.min(page, Math.max(totalPages - 1, 0));
  const shownCases = data.cases.slice(currentPage * pageSize, (currentPage + 1) * pageSize);
  const recorded = data.cases.flatMap((row) => selectedSystems.map((id) => row.values?.[id]?.[metric.id])).filter(hasNumber);
  const maxValue = metric.bounded ? 1 : Math.max(...recorded, 0);
  if (!data.cases.length) return <EmptyState title="Test Records Not Available">อ่านค่าเฉลี่ยที่กราฟเปรียบเทียบได้ ส่วน Heatmap ต้องใช้ค่ารายตัวอย่างทดสอบที่บันทึกจริง</EmptyState>;
  return <><div className="ve-heatmap-key"><span>{metric.direction === 'lower' ? 'เฉดเข้ม = ใช้เวลามาก' : 'เฉดเข้ม = คะแนนมาก'}</span><div><span>0</span><i /><span>{number.format(maxValue * (percent ? 100 : 1))}{percent ? '%' : metric.unit === 'seconds' ? ' วินาที' : ''}</span><span>— ไม่มีค่า</span></div></div><div className="ve-table-wrap"><table className="ve-heatmap"><caption className="sr-only">Heatmap {metric.label} รายตัวอย่างทดสอบ กดที่ค่าเพื่ออ่านผล</caption><thead><tr><th scope="col">ตัวอย่างทดสอบ</th>{selectedSystems.map((id) => <th scope="col" key={id}>{systemName(data, id)}</th>)}</tr></thead><tbody>{shownCases.map((row) => <tr key={row.id}><th scope="row">{row.id}</th>{selectedSystems.map((id) => { const value = row.values?.[id]?.[metric.id]; const valid = hasNumber(value); const intensity = valid && maxValue > 0 ? Math.max(0, Math.min(1, value / maxValue)) : 0; return <td key={id}><button type="button" className={`ve-heat-cell${!valid ? ' ve-missing' : ''}`} style={valid ? { '--ve-intensity': `${Math.round(10 + intensity * 65)}%` } : undefined} aria-label={`${row.id}, ${systemName(data, id)}, ${metric.label}: ${valid ? number.format(value * (percent ? 100 : 1)) + (percent ? '%' : metric.unit === 'seconds' ? ' วินาที' : '') : 'ไม่มีข้อมูล'}`} aria-pressed={selectedCase?.id === row.id && selectedCase?.systemId === id} onPointerEnter={() => onRead({ id: row.id, systemId: id, value, count: row.counts?.[id]?.[metric.id] })} onFocus={() => onRead({ id: row.id, systemId: id, value, count: row.counts?.[id]?.[metric.id] })} onClick={() => onRead({ id: row.id, systemId: id, value, count: row.counts?.[id]?.[metric.id] })}>{valid ? `${number.format(value * (percent ? 100 : 1))}${percent ? '%' : ''}` : '—'}</button></td>; })}</tr>)}</tbody></table></div><div className="ve-pagination"><p>{count.format(currentPage * pageSize + 1)}–{count.format(Math.min((currentPage + 1) * pageSize, data.cases.length))} จาก {count.format(data.cases.length)} ตัวอย่างทดสอบ</p><div><button className="ve-button" type="button" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)} aria-label="ตัวอย่างทดสอบหน้าก่อนหน้า">{icon('chevron_left')}</button><button className="ve-button" type="button" disabled={currentPage >= totalPages - 1} onClick={() => setPage(currentPage + 1)} aria-label="ตัวอย่างทดสอบหน้าถัดไป">{icon('chevron_right')}</button></div></div></>;
}

function TradeoffView({ data, metric, selected, percent, onRead }) {
  const timeMetric = data.metrics.find((entry) => entry.unit === 'seconds');
  const points = data.systems.map((system) => ({ name: system.name, id: system.id, x: timeMetric ? valueFor(data, system.id, timeMetric.id)?.value : null, y: valueFor(data, system.id, metric.id)?.value })).filter((row) => hasNumber(row.x) && hasNumber(row.y)).map((row) => ({ ...row, y: row.y * (percent ? 100 : 1) }));
  if (!timeMetric || metric.unit === 'seconds' || !points.length) return <EmptyState title="Matched Quality and Latency Required">เลือกมาตรวัดคุณภาพ ระบบจะแสดงเฉพาะกลยุทธ์ที่มีทั้งคะแนนและเวลาการค้นคืนจริง</EmptyState>;
  return <><div className="ve-chart" role="img" aria-label={`${metric.label} เทียบเวลาเฉลี่ยการค้นคืน แกนนอนวินาที แกนตั้งคะแนน`}><ResponsiveContainer width="100%" height={340}><ScatterChart margin={{ top: 20, right: 25, left: 0, bottom: 28 }}><CartesianGrid stroke="var(--ve-grid)" /><XAxis type="number" dataKey="x" name="เวลา" unit=" s" tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} label={{ value: 'เวลาการค้นคืนเฉลี่ย (วินาที)', position: 'bottom', fill: 'var(--ve-muted)', fontSize: 12 }} /><YAxis type="number" dataKey="y" name={metric.label} domain={metric.bounded ? [0, percent ? 100 : 1] : ['auto', 'auto']} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} width={45} /><Tooltip content={<ChartTooltip units={{ x: ' วินาที', y: percent ? '%' : ' คะแนน' }} />} cursor={{ strokeDasharray: '3 3' }} /><Scatter data={points} onMouseEnter={(point) => onRead({ systemId: point.payload?.id || point.id, metricId: metric.id })} onClick={(point) => onRead({ systemId: point.payload?.id || point.id, metricId: metric.id })} name="ระบบค้นคืน" isAnimationActive={false}>{points.map((point) => <Cell key={point.id} fill={point.id === selected ? 'var(--ve-series-a)' : 'var(--ve-series-b)'} />)}</Scatter></ScatterChart></ResponsiveContainer></div><p className="ve-chart-note">แนวนอนซ้าย = ใช้เวลาน้อย · แนวตั้งสูง = {metric.label} มาก ค่าทั้งสองเป็นค่าเฉลี่ยของระบบ ไม่ใช่คู่ข้อมูลของเคสปัจจุบัน</p><div className="ve-table-wrap"><table className="ve-table"><caption className="sr-only">ค่าจริงของกราฟคุณภาพและเวลา</caption><thead><tr><th scope="col">ระบบ</th><th scope="col">{metric.label}</th><th scope="col">เวลา (วินาที)</th></tr></thead><tbody>{points.map((point) => <tr key={point.id}><th scope="row">{point.name}</th><td>{number.format(point.y)}{percent ? '%' : ''}</td><td>{number.format(point.x)}</td></tr>)}</tbody></table></div></>;
}

function BenchmarkView({ data, chart, setChart, metricId, setMetricId, percent, setPercent }) {
  const [systemId, setSystemId] = useState(() => readParam('vizSystem', 'h2l-hybrid'));
  const [baselineId, setBaselineId] = useState(() => readParam('vizBaseline', 'basic'));
  const [selectedCase, setSelectedCase] = useState(null);
  const [hovered, setHovered] = useState(null);
  const metric = data.metrics.find((entry) => entry.id === metricId) || data.metrics.find((entry) => entry.id.startsWith('nDCG@')) || data.metrics[0];
  const selected = data.systems.some((entry) => entry.id === systemId) ? systemId : data.systems[0]?.id;
  const baseline = data.systems.some((entry) => entry.id === baselineId) ? baselineId : data.systems.find((entry) => entry.id !== selected)?.id;
  const selectedSystems = [...new Set([selected, baseline].filter(Boolean))];
  const usePercent = percent && metric?.bounded;
  const readingPoint = hovered?.chart === chart && hovered?.sourceMetric === metric?.id ? hovered : null;
  const readingMetric = data.metrics.find((entry) => entry.id === readingPoint?.metricId) || metric;
  const readingSystem = readingPoint?.systemId || selected;
  const activeAggregate = valueFor(data, readingSystem, readingMetric?.id);
  const comparison = valueFor(data, baseline, readingMetric?.id);
  const actualCase = chart === 'heatmap' && selectedCase?.metricId === metric?.id && selectedSystems.includes(selectedCase.systemId) ? selectedCase : null;
  const activeValue = actualCase ? actualCase.value : activeAggregate?.value;
  const delta = hasNumber(activeAggregate?.value) && hasNumber(comparison?.value) ? activeAggregate.value - comparison.value : null;
  const rows = data.systems.map((system) => { const entry = valueFor(data, system.id, metric?.id); return { id: system.id, name: system.name, value: entry?.value, n: entry?.n, chartValue: hasNumber(entry?.value) ? entry.value * (usePercent ? 100 : 1) : null, display: usePercent && hasNumber(entry?.value) ? `${number.format(entry.value * 100)}%` : formatMetricValue(entry?.value, metric) }; });
  useEffect(() => { const url = new URL(window.location.href); url.searchParams.set('vizSystem', systemId); url.searchParams.set('vizBaseline', baselineId); window.history.replaceState(window.history.state, '', url); }, [systemId, baselineId]);
  if (!metric || !selected) return <EmptyState title="Evaluation Measurements Not Available">ชุดข้อมูลนี้ไม่มีมาตรวัดหรือระบบที่มีผลการประเมิน</EmptyState>;
  const readPoint = (point) => setHovered({ ...point, chart, sourceMetric: metric.id });
  const exportCsv = () => {
    const escape = (value) => `"${String(value ?? '').replace(/^[=+@-]/, "'$&").replaceAll('"', '""')}"`;
    const csvRows = [['source', 'system', 'metric', 'raw_value', 'n'], ...data.aggregates.map((row) => [data.source.path, row.systemId, row.metricId, row.value, row.n])];
    const url = URL.createObjectURL(new Blob(['\uFEFF', csvRows.map((row) => row.map(escape).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8;' }));
    const link = document.createElement('a'); link.href = url; link.download = 'h2l-evaluation-recorded-values.csv'; link.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  return <>
    <div className="ve-source-line">{icon('database')}<span>ชุดผลการประเมินที่บันทึกไว้ <strong>{data.source.name}</strong></span><button type="button" className="ve-text-button" onClick={() => { const panel = document.getElementById('ve-provenance'); panel.open = true; panel.scrollIntoView({ block: 'start' }); }}>ดูที่มาของข้อมูล {icon('arrow_downward')}</button></div>
    <div className="ve-stats"><div><span>ตัวอย่างในชุดทดสอบ</span><strong>{hasNumber(data.source.datasetSize) ? count.format(data.source.datasetSize) : '—'}<small>ตัวอย่าง</small></strong></div><div><span>ระบบที่มีผลบันทึก</span><strong>{count.format(data.systems.length)}<small>ระบบ</small></strong></div><div><span>มาตรวัดที่อ่านได้</span><strong>{count.format(data.metrics.length)}<small>มาตรวัด</small></strong></div><div><span>ขอบเขตการค้นคืน</span><strong>{data.source.topK ? `Top ${data.source.topK}` : 'ตามไฟล์'}<small>{data.source.split || 'ไม่ระบุ split'}</small></strong></div></div>
    <div className="ve-controls"><label className="ve-field ve-metric-field">มาตรวัดที่ต้องการอ่าน<select value={metric.id} onChange={(event) => setMetricId(event.target.value)}>{data.metrics.map((entry) => <option key={entry.id} value={entry.id}>{entry.label}</option>)}</select></label><label className="ve-field">ระบบที่สนใจ<select value={selected} onChange={(event) => { setHovered(null); setSystemId(event.target.value); }}>{data.systems.map((system) => <option key={system.id} value={system.id}>{system.name}</option>)}</select></label><label className="ve-field">เทียบกับ<select value={baseline || ''} onChange={(event) => setBaselineId(event.target.value)}>{data.systems.map((system) => <option key={system.id} value={system.id}>{system.name}</option>)}</select></label><label className="ve-field">การแสดงคะแนน<select value={usePercent ? 'percent' : 'raw'} onChange={(event) => setPercent(event.target.value === 'percent')} disabled={!metric.bounded}><option value="raw">ค่าดิบ{metric.bounded ? ' 0–1' : ''}</option><option value="percent">ค่าดิบ × 100 (%)</option></select></label></div>
    <div className="ve-workspace">
      <section className="ve-panel ve-chart-panel" aria-labelledby="ve-chart-title">
        <div className="ve-panel-heading"><div><span className="ve-eyebrow">EVIDENCE EXPLORER</span><h2 id="ve-chart-title">{chart === 'radar' ? 'Retrieval Quality Profile' : chart === 'heatmap' ? `${metric.label} by Test Record` : chart === 'tradeoff' ? `${metric.label} vs Retrieval Time` : `${metric.label} by System`}</h2></div><button type="button" className="ve-button ve-export" onClick={exportCsv}>{icon('download')}<span>ส่งออก CSV</span></button></div>
        <div className="ve-chart-tabs" role="group" aria-label="รูปแบบกราฟ">{CHARTS.map((entry) => <button key={entry.id} type="button" aria-pressed={chart === entry.id} onClick={() => setChart(entry.id)}>{icon(entry.icon)}<span>{entry.label}<small>{entry.detail}</small></span></button>)}</div>
        {(chart === 'radar' || chart === 'heatmap') && <div className="ve-legend">{selectedSystems.map((id, index) => <span key={id}><i className={index ? 've-legend-b' : ''} />{systemName(data, id)}</span>)}</div>}
        {chart === 'radar' && <RadarView data={data} selectedSystems={selectedSystems} selectedMetric={metric} percent={usePercent} onRead={readPoint} />}
        {chart === 'heatmap' && <HeatmapView data={data} metric={metric} selectedSystems={selectedSystems} percent={usePercent} selectedCase={actualCase} onRead={(entry) => setSelectedCase({ ...entry, metricId: metric.id })} />}
        {chart === 'compare' && <><div className="ve-chart" role="img" aria-label={`กราฟแท่ง ${metric.label} ของแต่ละระบบ มีตารางตัวเลขด้านล่าง`}><ResponsiveContainer width="100%" height={Math.max(320, rows.length * 42)}><BarChart data={rows.filter((row) => hasNumber(row.chartValue))} onMouseMove={(state) => { const row = state.activePayload?.[0]?.payload; if (row) readPoint({ systemId: row.id, metricId: metric.id }); }} layout="vertical" margin={{ top: 12, right: 58, bottom: 20, left: 0 }}><CartesianGrid stroke="var(--ve-grid)" horizontal={false} /><XAxis type="number" domain={metric.bounded ? [0, usePercent ? 100 : 1] : [0, 'auto']} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} /><YAxis type="category" dataKey="name" width={112} tick={{ fill: 'var(--ve-text)', fontSize: 12 }} /><Tooltip content={<ChartTooltip percent={usePercent} />} cursor={{ fill: 'var(--ve-soft)' }} /><Bar dataKey="chartValue" name={metric.label} radius={[0, 3, 3, 0]} isAnimationActive={false}>{rows.filter((row) => hasNumber(row.chartValue)).map((row) => <Cell key={row.id} fill={row.id === selected ? 'var(--ve-series-a)' : 'var(--ve-series-b)'} />)}<LabelList dataKey="chartValue" position="right" formatter={(value) => number.format(value)} fill="var(--ve-text)" fontSize={12} /></Bar></BarChart></ResponsiveContainer><p className="ve-axis-caption">{metric.label}{usePercent ? ' (ค่าดิบ × 100)' : metric.unit === 'seconds' ? ' (วินาที)' : ' (0–1)'}</p></div><DataTable rows={rows} valueLabel={metric.label} onSelect={(id) => { setHovered(null); setSystemId(id); }} selected={selected} /></>}
        {chart === 'tradeoff' && <TradeoffView data={data} metric={metric} selected={readingSystem} percent={usePercent} onRead={readPoint} />}
      </section>
      <aside className="ve-reading" aria-live="polite" aria-atomic="true">
        <span className="ve-eyebrow">{readingPoint ? 'LIVE MEASUREMENT' : 'READ THE RESULT'}</span><h2>{readingMetric.label} Interpretation</h2><p className="ve-reading-system">{actualCase ? `${actualCase.id} · ${systemName(data, actualCase.systemId)}` : systemName(data, readingSystem)}</p>
        <div className="ve-main-value">{hasNumber(activeValue) ? number.format(activeValue * (usePercent ? 100 : 1)) : '—'}<span>{usePercent ? '%' : readingMetric.unit === 'seconds' ? 'วินาที' : '/ 1'}</span></div><p className="ve-value-context">{actualCase ? `ค่าเฉลี่ย ${readingMetric.caseLabel || readingMetric.label} ของตัวอย่างทดสอบนี้จาก ${hasNumber(actualCase.count) ? count.format(actualCase.count) : 'ไม่ระบุจำนวน'} รายการ` : `ค่าเฉลี่ยจาก ${hasNumber(activeAggregate?.n) ? count.format(activeAggregate.n) : 'ไม่ระบุจำนวน'} รายการที่มีค่า`}</p>
        {actualCase && <button className="ve-text-button" type="button" onClick={() => setSelectedCase(null)}>กลับไปอ่านค่าเฉลี่ยของระบบ {icon('arrow_forward')}</button>}
        <div className="ve-reading-divider" /><h3>How to Read This Metric</h3><p>{actualCase && ['MAP', 'MRR'].includes(readingMetric.id) && hasNumber(activeValue) ? `${readingMetric.caseLabel} ของตัวอย่างทดสอบนี้ = ${number.format(activeValue)} · ${readingMetric.interpretation}` : getMetricReading(readingMetric.id, activeValue)}</p><p>{readingMetric.description}</p>
        {readingMetric.formula && <div className="ve-formula"><span>วิธีคำนวณ</span><p>{readingMetric.formula}</p></div>}
        {usePercent && <p className="ve-notice">{hasNumber(activeValue) ? number.format(activeValue) : '—'} × 100 = {hasNumber(activeValue) ? number.format(activeValue * 100) : '—'}% เป็นการเปลี่ยนรูปแบบแสดงคะแนน ไม่ใช่ร้อยละโอกาสวินิจฉัยถูกต้อง</p>}
        {!actualCase && baseline && baseline !== readingSystem && <div className="ve-comparison-reading"><span>ผลต่างจาก {systemName(data, baseline)}</span><strong>{hasNumber(delta) ? `${delta > 0 ? '+' : ''}${number.format(delta * (usePercent ? 100 : 1))}` : '—'}<small>{usePercent ? ' จุดร้อยละ' : readingMetric.unit === 'seconds' ? ' วินาที' : ' คะแนน'}</small></strong><p>ผลต่างเชิงพรรณนา ยังไม่แสดงนัยสำคัญทางสถิติหรือช่วงความเชื่อมั่นที่ไม่ได้บันทึกไว้</p></div>}
        <div className="ve-reading-divider" /><p className="ve-domain-note">{icon('info')}มาตรวัดนี้ประเมินระบบค้นคืนเอกสาร ไม่ใช่คะแนนสุขภาพจิตหรือระดับความเสี่ยงของผู้รับบริการ</p>
      </aside>
    </div>
    <details className="ve-provenance" id="ve-provenance"><summary>{icon('fact_check')}ที่มาของข้อมูลและข้อจำกัด<span>ตรวจสอบย้อนกลับ</span>{icon('expand_more')}</summary><div><RelevanceProvenance source={data.source} selected={selected} /><p>ช่องที่ไม่มีข้อมูลแสดงเป็น — และไม่ถูกแทนด้วยศูนย์ ค่าเฉลี่ยและผลรายตัวอย่างทดสอบอาจต่างกันเมื่อจำนวนครั้งที่ประเมินแต่ละตัวอย่างไม่เท่ากัน</p>{data.warnings.length > 0 && <ul>{data.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul>}</div></details>
  </>;
}

export const VisualizationDashboard = ({ result = null, scope = 'overall' }) => {
  const [overallView, setOverallView] = useState(() => visualizationContext(window.location.search, Boolean(result)).overallView);
  const [chart, setChart] = useState(() => { const saved = readParam('vizChart', 'radar'); return CHARTS.some((entry) => entry.id === saved) ? saved : 'radar'; });
  const [metricId, setMetricId] = useState(() => readParam('vizMetric', 'nDCG@10'));
  const [percent, setPercent] = useState(() => readParam('vizFormat', 'raw') === 'percent');
  const [request, setRequest] = useState(0);
  const [state, setState] = useState({ status: 'loading', data: null, error: null });
  useEffect(() => {
    if (scope !== 'overall') return;
    const controller = new AbortController();
    fetchVisualizationData({ signal: controller.signal }).then((data) => { if (!controller.signal.aborted) setState({ status: 'ready', data, error: null }); }).catch((error) => { if (!controller.signal.aborted) setState({ status: 'error', data: null, error: error.message }); });
    return () => controller.abort();
  }, [request, scope]);
  useEffect(() => {
    const url = new URL(window.location.href);
    for (const [key, value] of Object.entries({ vizScope: scope, vizOverall: overallView, vizChart: chart, vizMetric: metricId, vizFormat: percent ? 'percent' : 'raw' })) url.searchParams.set(key, value);
    window.history.replaceState(window.history.state, '', url);
  }, [scope, overallView, chart, metricId, percent]);
  const sourceContext = useMemo(() => {
    if (!state.data) return [];
    const source = state.data.source;
    const relevance = source.relevance || {};
    const conflicts = new Set((relevance.groundTruthCodeConflicts || []).map((row) => row.caseId).filter(Boolean)).size;
    const history = relevance.artifactKind === 'rescored_recorded_rankings'
      ? 'ผลย้อนหลังจากอันดับค้นคืนเดิม ไม่ใช่การค้นคืนใหม่'
      : 'ผลการทดสอบการค้นคืนที่บันทึกไว้';
    const inputStatus = source.freshness?.taxonomy_hash_match === false ? ' · taxonomy ต่างจากรุ่นปัจจุบัน' : '';
    const hashStatus = relevance.hashMatch === false || relevance.sourceArtifactsHashMatch === false ? ' · ผลตรวจแหล่งข้อมูลไม่ตรงกับบันทึก' : '';
    const judgment = /automated|machine/i.test(`${relevance.method || ''} ${relevance.label || ''}`)
      ? 'relevance จากการจับคู่คำอัตโนมัติ ไม่ใช่การตัดสินจากผู้เชี่ยวชาญ'
      : relevance.method ? `วิธีตัดสิน relevance: ${relevance.method}` : 'ไม่มีบันทึกวิธีตัดสิน relevance';
    return [`${history}${inputStatus}${hashStatus}`, `${judgment} · ${conflicts ? `ground truth ${count.format(conflicts)} เคสต้องให้ผู้เชี่ยวชาญทบทวน` : 'ไม่ใช่ผลยืนยันทางคลินิก'}`];
  }, [state.data]);
  const retry = () => { setState({ status: 'loading', data: null, error: null }); setRequest((value) => value + 1); };
  return <div className="ve-dashboard">
    <header className="ve-header"><div><p className="ve-eyebrow">{scope === 'case' ? 'CURRENT CASE / VISUAL ANALYTICS' : 'SYSTEM / VISUAL ANALYTICS'}</p><h1>{scope === 'case' ? 'สำรวจผลของเคสนี้' : 'ภาพรวมผลของระบบ'}</h1><p>{scope === 'case' ? 'เปิดดูคะแนน เอกสาร และเวลาจากการประเมินเคสปัจจุบัน' : 'เปรียบเทียบ Baseline และ H2L จากชุดทดสอบที่บันทึกไว้'}</p></div><a className="ve-button" href={scope === 'case' ? '#/visualizations' : '#/case-visualizations'}>{icon(scope === 'case' ? 'monitoring' : 'clinical_notes')}{scope === 'case' ? 'ไปที่ภาพรวมระบบ' : 'เปิดผลเคสปัจจุบัน'}</a></header>
    <div className="ve-scope-context"><div><span className="ve-eyebrow">{scope === 'case' ? 'CURRENT ASSESSMENT' : 'COMPLETE TEST SET'}</span><h2>{scope === 'case' ? 'Current Case Results' : 'Baseline vs H2L'}</h2><p>{scope === 'case' ? 'แสดงเฉพาะผลตอบกลับของเคสที่ประเมินครั้งล่าสุดในเซสชันนี้ เมื่อแก้ไขข้อมูลเคสหรือค่าการประเมิน ต้องประเมินใหม่ก่อนอ่านผล' : 'แสดงผลการทดสอบที่บันทึกไว้ของ 4 คู่โมเดล แยกจากผลเคสที่กำลังประเมิน แต่ละกราฟใช้ค่าจากชุดข้อมูลและขอบเขตที่ระบุ'}</p></div>{scope === 'overall' && <div className="ve-overall-views" role="group" aria-label="รูปแบบการอ่านผลภาพรวม"><button type="button" aria-pressed={overallView === 'comparison'} onClick={() => setOverallView('comparison')}>{icon('compare_arrows')}Model Comparison</button><button type="button" aria-pressed={overallView === 'metrics'} onClick={() => setOverallView('metrics')}>{icon('query_stats')}Metric Explorer</button></div>}</div>
    {scope === 'case' ? <CaseView key={result?.case_id || 'no-case'} result={result} /> : <>
      {state.status === 'loading' && <div className="ve-loading" role="status"><span className="ve-loading-dot" /><strong>กำลังอ่านผลการประเมิน…</strong><p>รอข้อมูลจากแหล่งบันทึกผลก่อนแสดงกราฟ</p></div>}
      {state.status === 'error' && <div role="alert"><EmptyState title="Evaluation Data Unavailable" action={<button type="button" className="ve-button ve-primary-button" onClick={retry}>{icon('refresh')}ลองโหลดใหม่</button>}>ตรวจสอบการเชื่อมต่อ API แล้วลองอีกครั้ง · {state.error}</EmptyState></div>}
      {state.status === 'ready' && <>{sourceContext.length > 0 && <div className="ve-notice ve-source-warning">{icon('info')}<div><strong>บริบทของชุดข้อมูลนี้</strong>{sourceContext.map((fact) => <p key={fact}>{fact}</p>)}</div></div>}{overallView === 'comparison' ? <><CaseOutcomeExplorer data={state.data} /><AdvancedEvidenceAtlas data={state.data} /><details className="ve-provenance"><summary>{icon('fact_check')}ที่มาของข้อมูลและข้อจำกัด<span>ตรวจสอบย้อนกลับ</span>{icon('expand_more')}</summary><div><RelevanceProvenance source={state.data.source} selected="h2l-hybrid" />{state.data.warnings.length > 0 && <ul>{state.data.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul>}</div></details><LegacyReportDisclosure /></> : <BenchmarkView data={state.data} chart={chart} setChart={setChart} metricId={metricId} setMetricId={setMetricId} percent={percent} setPercent={setPercent} />}</>}
    </>}
    <footer className="ve-footer"><span>{scope === 'case' ? 'แหล่งข้อมูล: ผลการประเมินเคสครั้งล่าสุดในเซสชันนี้' : 'แหล่งข้อมูล: ผลการทดสอบที่บันทึกไว้ · รายละเอียดแหล่งอ้างอิงอยู่ในแต่ละมุมมอง'}</span><span>ข้อมูลที่ไม่มีแสดงเป็น —</span></footer>
  </div>;
};

export default VisualizationDashboard;
