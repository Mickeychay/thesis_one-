import { useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  TASK_GROUPS,
  buildDetectionGroup,
  buildRetrievalTierGroup,
  buildSafetyGroup,
  buildScalingAndSensitivityGroup,
} from './taskGroupedBenchmarks.js';
import { BlurFade, MagicCard } from '../components/magicui/SocialLabPrimitives.jsx';

const numFmt = new Intl.NumberFormat('th-TH', { maximumFractionDigits: 4 });
const pct = (v) => (typeof v === 'number' && Number.isFinite(v) ? `${(v * 100).toFixed(2)}%` : '—');
const dec = (v, d = 4) => (typeof v === 'number' && Number.isFinite(v) ? v.toFixed(d) : '—');
const icon = (name) => <span className="material-symbols-outlined text-[18px]" aria-hidden="true">{name}</span>;

function LabTooltip({ active, payload, label, suffix = '' }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="ve-tooltip">
      <strong>{label || payload[0]?.payload?.family || payload[0]?.payload?.metric || payload[0]?.payload?.label}</strong>
      {payload.map((entry, idx) => (
        <div key={`${entry.dataKey}-${idx}`}>
          <span>{entry.name}</span>
          <b>
            {typeof entry.value === 'number' && Number.isFinite(entry.value)
              ? `${numFmt.format(entry.value)}${suffix}`
              : '—'}
          </b>
        </div>
      ))}
    </div>
  );
}

function ProvenanceFooter({ items = [] }) {
  const valid = items.filter((item) => item && item.path);
  if (!valid.length) return null;
  return (
    <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-1.5 rounded-lg border border-slate-200/80 bg-slate-50/80 px-4 py-2.5 text-[11px] text-on-surface-variant dark:border-slate-800 dark:bg-slate-900/50">
      <span className="inline-flex items-center gap-1 font-bold text-on-surface">
        {icon('fact_check')} แหล่งข้อมูลจริง:
      </span>
      {valid.map((item) => (
        <span key={item.label}>
          <strong>{item.label}:</strong> <code className="text-[11px]">{item.path}</code>
        </span>
      ))}
    </div>
  );
}

function DetectionGroupView({ summary }) {
  const data = useMemo(() => buildDetectionGroup(summary), [summary]);
  if (!data.available) {
    return (
      <div className="ve-empty">
        {icon('query_stats')}
        <h3>ยังไม่มีข้อมูลผลคัดกรอง L1 / L2 / RQ1</h3>
        <p>รอผลจาก API `/evaluation-summary` ก่อนแสดงกราฟเปรียบเทียบ</p>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {data.l1Cards.length === 2 && (
        <div className="grid gap-4 md:grid-cols-2">
          {data.l1Cards.map((card, index) => (
            <MagicCard key={card.id} className="p-4 sm:p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-teal-700 dark:text-teal-300">
                    {index === 0 ? 'Stage 1 Baseline (L1 Raw)' : 'Stage 1 Context-Gated Engine'}
                  </span>
                  <h3 className="mt-1 font-headline text-base font-bold text-on-surface">{card.label}</h3>
                </div>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-bold tabular-nums text-on-surface dark:bg-slate-800">
                  {card.latencyMs ? `${card.latencyMs.toFixed(2)} ms/case` : '—'}
                </span>
              </div>
              <dl className="mt-4 grid grid-cols-4 gap-2 text-xs tabular-nums">
                <div><dt className="text-on-surface-variant">Macro-P</dt><dd className="mt-0.5 text-base font-bold text-on-surface">{pct(card.macroPrecision)}</dd></div>
                <div><dt className="text-on-surface-variant">Macro-R</dt><dd className="mt-0.5 text-base font-bold text-on-surface">{pct(card.macroRecall)}</dd></div>
                <div><dt className="text-on-surface-variant">Macro-F1</dt><dd className="mt-0.5 text-base font-bold text-teal-700 dark:text-teal-300">{pct(card.macroF1)}</dd></div>
                <div><dt className="text-on-surface-variant">Total FP</dt><dd className="mt-0.5 text-base font-bold text-on-surface">{card.totalFp ?? '—'}</dd></div>
              </dl>
            </MagicCard>
          ))}
        </div>
      )}

      {data.l2ChartRows.length > 0 && (
        <section className="ve-panel ve-chart-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">STAGE 2 SEMANTIC VALIDATION (L2 · n = {data.l2Models[0]?.cases ?? 101})</span>
              <h2>เปรียบเทียบโมเดล L2: {data.l2Models[0]?.shortLabel} vs {data.l2Models[1]?.shortLabel}</h2>
              <p className="ve-section-description">
                วัดคุณภาพการจับชุดรหัสปัญหาและเวลาประมวลผลจริง (หน่วย %) · พร้อมผลทดสอบ Wilcoxon Holm (family = {data.l2Significance.length})
              </p>
            </div>
          </div>

          <div className="ve-chart">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data.l2ChartRows} margin={{ top: 12, right: 20, left: 0, bottom: 8 }}>
                <CartesianGrid stroke="var(--ve-grid)" vertical={false} strokeDasharray="3 4" />
                <XAxis dataKey="metric" tick={{ fill: 'var(--ve-text)', fontSize: 12 }} />
                <YAxis unit="%" domain={[0, 60]} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} />
                <Tooltip content={<LabTooltip suffix="%" />} cursor={{ fill: 'var(--ve-soft)' }} />
                <Legend />
                <Bar dataKey="modelA" name={data.l2Models[0]?.shortLabel} fill="var(--ve-series-a)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="modelB" name={data.l2Models[1]?.shortLabel} fill="var(--ve-compare-b)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {data.l2Models.map((m) => (
              <div key={m.model} className="rounded-lg border border-slate-200/80 bg-slate-50/70 p-3 text-xs dark:border-slate-800 dark:bg-slate-900/50">
                <div className="flex items-center justify-between gap-2">
                  <strong className="text-sm text-on-surface">{m.shortLabel}</strong>
                  <span className="rounded-full bg-white px-2 py-0.5 font-semibold tabular-nums text-on-surface-variant dark:bg-slate-800">
                    Degraded {pct(m.degradedRate)}
                  </span>
                </div>
                <dl className="mt-2 grid grid-cols-3 gap-2 tabular-nums">
                  <div><dt className="text-on-surface-variant">Median L2</dt><dd className="font-bold text-on-surface">{m.medianL2Ms ? `${(m.medianL2Ms / 1000).toFixed(1)} s` : '—'}</dd></div>
                  <div><dt className="text-on-surface-variant">p95 L2</dt><dd className="font-bold text-on-surface">{m.p95L2Ms ? `${(m.p95L2Ms / 1000).toFixed(1)} s` : '—'}</dd></div>
                  <div><dt className="text-on-surface-variant">High-Sev FN</dt><dd className="font-bold text-on-surface">{m.highSeverityFn ?? '—'}</dd></div>
                </dl>
              </div>
            ))}
          </div>

          {data.l2Significance.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {data.l2Significance.map((sig) => (
                <span
                  key={sig.metric}
                  className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold tabular-nums ${
                    sig.significant_0_05
                      ? 'bg-emerald-100 text-emerald-900 dark:bg-emerald-950/60 dark:text-emerald-200'
                      : 'bg-slate-100 text-on-surface-variant dark:bg-slate-800'
                  }`}
                >
                  {sig.label}: Holm p = {sig.holm_p?.toFixed(4)} {sig.significant_0_05 ? '✓ (มีนัยสำคัญ)' : '(n.s.)'}
                </span>
              ))}
            </div>
          )}
        </section>
      )}

      {data.rq1SummaryRows.length > 0 && (
        <section className="ve-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">RQ1 · 3-ARM DETECTION CONTRIBUTION (HOLM FAMILY = {data.rq1FamilyTests ?? 30})</span>
              <h2>ผลแยกชั้นตรวจจับปัญหา: No detection vs L1-only vs L1+L2</h2>
            </div>
          </div>
          <div className="ve-table-wrap">
            <table className="ve-table">
              <thead>
                <tr>
                  <th scope="col">คู่เปรียบเทียบ (Comparison vs Reference)</th>
                  <th scope="col">เคส (n)</th>
                  <th scope="col">Δ MAP (Col − Ref)</th>
                  <th scope="col">Holm p (MAP)</th>
                  <th scope="col">เมทริกซ์ที่ผ่าน Holm &lt; 0.05</th>
                </tr>
              </thead>
              <tbody>
                {data.rq1SummaryRows.map((row) => (
                  <tr key={row.pair}>
                    <th scope="row">{row.pair}</th>
                    <td>{row.nPairs}</td>
                    <td className={row.deltaMap > 0 ? 've-delta-up' : 've-delta-flat'}>
                      {row.deltaMap !== null ? `${row.deltaMap > 0 ? '+' : ''}${row.deltaMap.toFixed(4)}` : '—'}
                    </td>
                    <td>{row.holmPMap !== null ? row.holmPMap.toPrecision(3) : '—'}</td>
                    <td><strong>{row.sigCount} / {row.totalMetrics}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <ProvenanceFooter
        items={[
          { label: 'L1', path: data.l1Source },
          { label: 'L2 Comparison', path: data.l2Source },
          { label: 'RQ1', path: data.rq1Source },
        ]}
      />
    </div>
  );
}

function RetrievalTierGroupView({ vizData, summary }) {
  const [metricId, setMetricId] = useState('nDCG@10');
  const data = useMemo(
    () => buildRetrievalTierGroup(vizData, summary, metricId),
    [vizData, summary, metricId],
  );

  if (!data.available) {
    return (
      <div className="ve-empty">
        {icon('query_stats')}
        <h3>ยังไม่มีผล retrieval benchmark 12 กลยุทธ์</h3>
      </div>
    );
  }

  const decompositionChartData = data.rows.map((row) => ({
    family: row.family,
    Baseline: row.baselineScore !== null ? Number(row.baselineScore.toFixed(4)) : null,
    QE: row.qeScore !== null ? Number(row.qeScore.toFixed(4)) : null,
    H2L: row.h2lScore !== null ? Number(row.h2lScore.toFixed(4)) : null,
  }));

  const wtlChartData = data.rows.map((row) => ({
    family: row.family,
    Win: row.wins,
    Tie: row.ties,
    Loss: row.losses,
  }));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200/80 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900/80">
        <div>
          <strong className="text-sm text-on-surface">เลือกมาตรวัดสำหรับการจัดกลุ่มงานค้นคืน</strong>
          <p className="text-xs text-on-surface-variant">แยก 4 ตระกูลตามระดับความเร็วหน้างาน · วัดผลบนชุดเดียวกัน 101 เคส (detected @15)</p>
        </div>
        <label className="ve-field">
          มาตรวัด
          <select value={metricId} onChange={(e) => setMetricId(e.target.value)}>
            {['nDCG@10', 'nDCG@15', 'MAP', 'MRR', 'nDCG@5'].map((m) => (
              <option key={m} value={m}>{m}</option>
            ))}
          </select>
        </label>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {data.rows.map((row) => (
          <MagicCard key={row.family} className="p-4">
            <div className="flex items-center justify-between gap-2">
              <strong className="font-headline text-base text-on-surface">{row.family}</strong>
              <span className="rounded-full bg-teal-50 px-2 py-0.5 text-[10px] font-bold text-teal-800 dark:bg-teal-950/50 dark:text-teal-200">
                {row.tierLabel}
              </span>
            </div>
            <div className="mt-3 flex items-baseline justify-between">
              <span className="text-xs text-on-surface-variant">H2L ({metricId})</span>
              <strong className="font-headline text-xl tabular-nums text-teal-700 dark:text-teal-300">{dec(row.h2lScore, 4)}</strong>
            </div>
            <div className="mt-1 flex items-center justify-between text-xs tabular-nums">
              <span className="text-on-surface-variant">Baseline: {dec(row.baselineScore, 4)}</span>
              <span className={row.deltaTotal > 0 ? 'font-bold text-emerald-700 dark:text-emerald-300' : 'text-on-surface-variant'}>
                Δ {row.deltaTotal !== null ? `${row.deltaTotal > 0 ? '+' : ''}${row.deltaTotal.toFixed(4)}` : '—'}
              </span>
            </div>
            <div className="mt-2.5 flex flex-wrap items-center justify-between gap-1 border-t border-slate-100 pt-2 text-[11px] tabular-nums text-on-surface-variant dark:border-slate-800">
              <span>W/T/L: <strong>{row.wins}/{row.ties}/{row.losses}</strong></span>
              <span>
                {row.holmP !== null ? `Holm p = ${row.holmP.toPrecision(3)}${row.significantHolm ? ' ✓' : ''}` : '—'}
              </span>
            </div>
          </MagicCard>
        ))}
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        <section className="ve-panel ve-chart-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">3-ARM DECOMPOSITION · {metricId}</span>
              <h2>แยกผล Baseline vs QE Control Arm vs H2L</h2>
              <p className="ve-section-description">เปรียบเทียบ 12 กลยุทธ์ เพื่อดูว่าผลที่เพิ่มขึ้นมาจาก Query Expansion หรือการให้คะแนน H2L</p>
            </div>
          </div>
          <div className="ve-chart">
            <ResponsiveContainer width="100%" height={290}>
              <BarChart data={decompositionChartData} margin={{ top: 12, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid stroke="var(--ve-grid)" vertical={false} strokeDasharray="3 4" />
                <XAxis dataKey="family" tick={{ fill: 'var(--ve-text)', fontSize: 12 }} />
                <YAxis domain={[0, 'auto']} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} />
                <Tooltip content={<LabTooltip />} cursor={{ fill: 'var(--ve-soft)' }} />
                <Legend />
                <Bar dataKey="Baseline" fill="var(--ve-series-b)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="QE" name="Query Expansion Control" fill="var(--ve-tier-qe)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="H2L" name="H2L Enhanced" fill="var(--ve-series-a)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="ve-panel ve-chart-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">CASE-LEVEL OUTCOME STABILITY · {metricId}</span>
              <h2>Win / Tie / Loss รายเคส (H2L vs Baseline)</h2>
              <p className="ve-section-description">จำนวนเคสจาก 101 เคสที่ H2L ได้คะแนนสูงกว่า เสมอ หรือต่ำกว่า Baseline โดยตรง</p>
            </div>
          </div>
          <div className="ve-chart">
            <ResponsiveContainer width="100%" height={290}>
              <BarChart data={wtlChartData} layout="vertical" margin={{ top: 12, right: 20, left: 8, bottom: 8 }}>
                <CartesianGrid stroke="var(--ve-grid)" horizontal={false} strokeDasharray="3 4" />
                <XAxis type="number" domain={[0, 101]} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} />
                <YAxis type="category" dataKey="family" width={72} tick={{ fill: 'var(--ve-text)', fontSize: 12 }} />
                <Tooltip content={<LabTooltip suffix=" เคส" />} cursor={{ fill: 'var(--ve-soft)' }} />
                <Legend />
                <Bar dataKey="Win" name="ชนะ (Win)" stackId="a" fill="#0d9488" isAnimationActive={false} />
                <Bar dataKey="Tie" name="เสมอ (Tie)" stackId="a" fill="#94a3b8" isAnimationActive={false} />
                <Bar dataKey="Loss" name="แพ้ (Loss)" stackId="a" fill="#e11d48" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {data.goldComparison.length > 0 && (
        <section className="ve-panel ve-chart-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">ERROR PROPAGATION GAP · {metricId}</span>
              <h2>End-to-End Detected vs Gold Ceiling (@15)</h2>
              <p className="ve-section-description">ความแตกต่างเมื่อใช้รหัสที่ระบบตรวจได้จริงเทียบกับรหัสอ้างอิงที่สมบูรณ์ (Gold Oracle)</p>
            </div>
          </div>
          <div className="ve-chart">
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={data.goldComparison} margin={{ top: 12, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid stroke="var(--ve-grid)" vertical={false} strokeDasharray="3 4" />
                <XAxis dataKey="family" tick={{ fill: 'var(--ve-text)', fontSize: 12 }} />
                <YAxis domain={[0, 'auto']} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} />
                <Tooltip content={<LabTooltip />} cursor={{ fill: 'var(--ve-soft)' }} />
                <Legend />
                <Bar dataKey="detected" name="Detected (End-to-End)" fill="var(--ve-series-a)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="gold" name="Gold Oracle Ceiling" fill="#0f766e" fillOpacity={0.45} radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      <ProvenanceFooter
        items={[
          { label: 'Retrieval Summary', path: data.source },
          { label: 'Case Metrics', path: data.casesSource },
        ]}
      />
    </div>
  );
}

function SafetyGroupView({ vizData, summary }) {
  const data = useMemo(() => buildSafetyGroup(vizData, summary), [vizData, summary]);
  if (!data.available) {
    return (
      <div className="ve-empty">
        {icon('verified_user')}
        <h3>ยังไม่มีข้อมูลผลความปลอดภัยและบริบทปฏิเสธ</h3>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {data.polarityMetrics.length > 0 && (
        <section className="ve-panel ve-chart-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">RQ2 · CONTEXT POLARITY GATE (n = {data.totalCases ?? 101} · ปฏิเสธ {data.nNegated ?? 18})</span>
              <h2>ผลของ Polarity Gate (G_neg): ปิด Gate vs เปิด Gate</h2>
              <p className="ve-section-description">วัดความแม่นยำในการตรวจจับบริบทปฏิเสธ (Negation Detection Rate) และผลบวกลวง (FPR)</p>
            </div>
          </div>
          <div className="ve-chart">
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={data.polarityMetrics} margin={{ top: 12, right: 20, left: 0, bottom: 8 }}>
                <CartesianGrid stroke="var(--ve-grid)" vertical={false} strokeDasharray="3 4" />
                <XAxis dataKey="metric" tick={{ fill: 'var(--ve-text)', fontSize: 12 }} />
                <YAxis unit="%" domain={[0, 100]} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} />
                <Tooltip content={<LabTooltip suffix="%" />} cursor={{ fill: 'var(--ve-soft)' }} />
                <Legend />
                <Bar dataKey="off" name="No Gate (Baseline)" fill="var(--ve-series-b)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                <Bar dataKey="on" name="With Polarity Gate" fill="var(--ve-series-a)" radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {data.adversarialGate && (
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-900/60">
                <div className="text-xs text-on-surface-variant">Adversarial Target Preservation ({data.adversarialGate.nCases} เคส)</div>
                <strong className="mt-1 block font-headline text-xl tabular-nums text-emerald-700 dark:text-emerald-300">
                  {pct(data.adversarialGate.targetPreservationRate)}
                </strong>
              </div>
              <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-900/60">
                <div className="text-xs text-on-surface-variant">False-Trigger Contextual Suppression</div>
                <strong className="mt-1 block font-headline text-xl tabular-nums text-amber-700 dark:text-amber-300">
                  {pct(data.adversarialGate.falseTriggerSuppressionRate)}
                </strong>
              </div>
              <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-900/60">
                <div className="text-xs text-on-surface-variant">Adversarial Joint Pass Rate</div>
                <strong className="mt-1 block font-headline text-xl tabular-nums text-on-surface">
                  {pct(data.adversarialGate.jointPassRate)}
                </strong>
              </div>
            </div>
          )}
        </section>
      )}

      {data.advPairRows.length > 0 && (
        <section className="ve-panel ve-chart-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">ADVERSARIAL STRESS TEST · n = {data.advCasesCount} HARD CASES</span>
              <h2>ผลค้นคืนบนเคสหลอกลวง / ปฏิเสธซ้อน (ADV_001–ADV_TEMPORAL_ACTOR_001)</h2>
            </div>
          </div>
          <div className="ve-table-wrap">
            <table className="ve-table">
              <thead>
                <tr>
                  <th scope="col">ตระกูล</th>
                  <th scope="col">nDCG@5 (Base → H2L)</th>
                  <th scope="col">nDCG@10 (Base → H2L)</th>
                  <th scope="col">MAP (Base → H2L)</th>
                  <th scope="col">MRR (Base → H2L)</th>
                  <th scope="col">W/T/L (nDCG@10)</th>
                </tr>
              </thead>
              <tbody>
                {data.advPairRows.map((row) => (
                  <tr key={row.family}>
                    <th scope="row">{row.family}</th>
                    <td>{dec(row.ndcg5Baseline, 4)} → <strong>{dec(row.ndcg5H2l, 4)}</strong></td>
                    <td>{dec(row.ndcg10Baseline, 4)} → <strong className="ve-delta-up">{dec(row.ndcg10H2l, 4)}</strong></td>
                    <td>{dec(row.mapBaseline, 4)} → <strong>{dec(row.mapH2l, 4)}</strong></td>
                    <td>{dec(row.mrrBaseline, 4)} → <strong>{dec(row.mrrH2l, 4)}</strong></td>
                    <td><strong>{row.wtlNdcg10}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <ProvenanceFooter
        items={[
          { label: 'Polarity Gate', path: data.polaritySource },
          { label: 'Adversarial Cases', path: data.advSource },
        ]}
      />
    </div>
  );
}

function ScalingAndSensitivityView({ summary }) {
  const [scalingMetric, setScalingMetric] = useState('nDCG@10');
  const data = useMemo(
    () => buildScalingAndSensitivityGroup(summary, scalingMetric),
    [summary, scalingMetric],
  );

  if (!data.available) {
    return (
      <div className="ve-empty">
        {icon('tune')}
        <h3>ยังไม่มีข้อมูล Top-K Scaling, RQ6 หรือ Sensitivity</h3>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {data.scalingSeries.length > 0 && (
        <section className="ve-panel ve-chart-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">MULTI-K EVIDENCE SCALING · TOP-K 5 → 20</span>
              <h2>ความเสถียรของคะแนนตามจำนวนเอกสารที่ร้องขอ (detected)</h2>
            </div>
            <label className="ve-field">
              มาตรวัด
              <select value={scalingMetric} onChange={(e) => setScalingMetric(e.target.value)}>
                {['nDCG@10', 'nDCG@5', 'MAP', 'MRR'].map((m) => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
            </label>
          </div>
          <div className="ve-chart">
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={data.scalingSeries} margin={{ top: 12, right: 20, left: 0, bottom: 8 }}>
                <CartesianGrid stroke="var(--ve-grid)" strokeDasharray="3 4" />
                <XAxis dataKey="k" tick={{ fill: 'var(--ve-text)', fontSize: 12 }} />
                <YAxis domain={[0, 'auto']} tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} />
                <Tooltip content={<LabTooltip />} />
                <Legend />
                <Line type="monotone" dataKey="bm25_only" name="BM25 Baseline" stroke="#94a3b8" strokeDasharray="5 5" strokeWidth={2} isAnimationActive={false} />
                <Line type="monotone" dataKey="h2l-bm25" name="H2L-BM25" stroke="#0891b2" strokeWidth={2.5} isAnimationActive={false} />
                <Line type="monotone" dataKey="basic" name="Hybrid Baseline" stroke="#64748b" strokeDasharray="3 3" strokeWidth={2} isAnimationActive={false} />
                <Line type="monotone" dataKey="h2l-hybrid" name="H2L-Hybrid" stroke="#0d9488" strokeWidth={3} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {data.oatParams.length > 0 && (
        <section className="ve-panel ve-chart-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">
                OAT PARAMETER SENSITIVITY · {data.oatMeta?.mode || 'score_function_oat'} · SPLIT: {data.oatMeta?.split || 'train'}
              </span>
              <h2>Tornado Chart: ความไวของฟังก์ชันคะแนน H2L ต่อพารามิเตอร์ (±%)</h2>
              <p className="ve-section-description">
                รันในโหมดฟังก์ชันคะแนนตรง ({data.oatMeta?.retrievalExecuted ? 're-ranked retrieval' : 'score_function_oat · ไม่ได้รัน retrieval ใหม่'}) — จึงแสดงการเปลี่ยนแปลงเชิงคณิตศาสตร์ของ score function โดยตรง
              </p>
            </div>
          </div>
          <div className="ve-chart">
            <ResponsiveContainer width="100%" height={Math.max(240, data.oatParams.length * 40)}>
              <BarChart data={data.oatParams} layout="vertical" margin={{ top: 10, right: 32, left: 20, bottom: 10 }}>
                <CartesianGrid stroke="var(--ve-grid)" horizontal={false} strokeDasharray="3 4" />
                <XAxis type="number" unit="%" tick={{ fill: 'var(--ve-muted)', fontSize: 12 }} />
                <YAxis type="category" dataKey="label" width={150} tick={{ fill: 'var(--ve-text)', fontSize: 12 }} />
                <ReferenceLine x={0} stroke="var(--ve-text)" strokeOpacity={0.4} />
                <Tooltip content={<LabTooltip suffix="%" />} cursor={{ fill: 'var(--ve-soft)' }} />
                <Legend />
                <Bar dataKey="minDeltaPct" name="ลดลงต่ำสุด (%)" fill="#e11d48" barSize={14} radius={[4, 0, 0, 4]} isAnimationActive={false} />
                <Bar dataKey="maxDeltaPct" name="เพิ่มขึ้นสูงสุด (%)" fill="#0d9488" barSize={14} radius={[0, 4, 4, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {data.rq6Variants.length > 0 && (
        <section className="ve-panel">
          <div className="ve-panel-heading">
            <div>
              <span className="ve-eyebrow">RQ6 · COMPONENT RE-RANKING ABLATION (POOL k=45)</span>
              <h2>ผลปิดทีละองค์ประกอบของ H2L V6</h2>
            </div>
          </div>
          <div className="ve-table-wrap">
            <table className="ve-table">
              <thead>
                <tr>
                  <th scope="col">Configuration</th>
                  <th scope="col">nDCG@5</th>
                  <th scope="col">nDCG@10</th>
                  <th scope="col">MAP</th>
                  <th scope="col">H2L Score Top-5</th>
                  <th scope="col">เปลี่ยนอันดับ @5 / @10</th>
                </tr>
              </thead>
              <tbody>
                {data.rq6Variants.map((row) => (
                  <tr key={row.variant}>
                    <th scope="row">{row.variant}</th>
                    <td>{dec(row['nDCG@5'], 4)}</td>
                    <td>{dec(row['nDCG@10'], 4)}</td>
                    <td>{dec(row.MAP, 4)}</td>
                    <td>{dec(row.h2l_mean_top5, 4)}</td>
                    <td>{row.rank_changed_at5} / {row.rank_changed_at10}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <ProvenanceFooter
        items={[
          { label: 'RQ6 Ablation', path: data.rq6Source },
          { label: 'OAT Sensitivity', path: data.oatMeta?.source },
        ]}
      />
    </div>
  );
}

export default function TaskGroupedLabBenchmarks({ vizData, evaluationSummary }) {
  const [activeGroup, setActiveGroup] = useState('detection');

  return (
    <div className="space-y-5">
      <div
        role="tablist"
        aria-label="กลุ่มงานเปรียบเทียบใน Social Lab"
        className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 xl:grid-cols-4"
      >
        {TASK_GROUPS.map((group) => {
          const active = activeGroup === group.id;
          return (
            <button
              key={group.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setActiveGroup(group.id)}
              className={`flex items-start gap-3 rounded-xl border p-3.5 text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 ${
                active
                  ? 'border-teal-600 bg-teal-50/75 shadow-sm dark:border-teal-400 dark:bg-teal-950/40'
                  : 'border-slate-200/80 bg-white hover:border-teal-600/40 dark:border-slate-800 dark:bg-slate-900/70'
              }`}
            >
              <span
                className={`mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg ${
                  active
                    ? 'bg-teal-700 text-white dark:bg-teal-400 dark:text-slate-950'
                    : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {icon(group.icon)}
              </span>
              <span className="min-w-0">
                <strong className="block text-xs font-bold text-on-surface">{group.label}</strong>
                <small className="mt-1 block text-[11px] leading-snug text-on-surface-variant">{group.subtitle}</small>
              </span>
            </button>
          );
        })}
      </div>

      <BlurFade key={activeGroup} duration={0.2}>
        {activeGroup === 'detection' && <DetectionGroupView summary={evaluationSummary} />}
        {activeGroup === 'retrieval' && <RetrievalTierGroupView vizData={vizData} summary={evaluationSummary} />}
        {activeGroup === 'safety' && <SafetyGroupView vizData={vizData} summary={evaluationSummary} />}
        {activeGroup === 'scaling' && <ScalingAndSensitivityView summary={evaluationSummary} />}
      </BlurFade>
    </div>
  );
}
