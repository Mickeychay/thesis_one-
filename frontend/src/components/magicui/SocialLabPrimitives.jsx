import React, { useId, useRef } from 'react';
import { motion as Motion, useReducedMotion } from 'framer-motion';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs) {
  return twMerge(clsx(inputs));
}

/**
 * Magic UI `blur-fade` pattern: subtle vertical + blur entrance that respects
 * `prefers-reduced-motion: reduce` and adds zero layout thrash.
 */
export function BlurFade({
  children,
  className,
  delay = 0,
  duration = 0.28,
  yOffset = 8,
}) {
  const shouldReduceMotion = useReducedMotion();
  if (shouldReduceMotion) {
    return <div className={className}>{children}</div>;
  }
  return (
    <Motion.div
      initial={{ opacity: 0, y: yOffset, filter: 'blur(4px)' }}
      animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
      transition={{ delay, duration, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </Motion.div>
  );
}

/**
 * Magic UI `magic-card` pattern: GPU-friendly pointer-tracked radial spotlight
 * using CSS custom properties (no React state updates on pointermove).
 */
export function MagicCard({
  children,
  className,
  spotlightColor = 'rgba(13, 148, 136, 0.12)',
  as = 'div',
  ...props
}) {
  const cardRef = useRef(null);

  const handlePointerMove = (event) => {
    const el = cardRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    el.style.setProperty('--magic-x', `${event.clientX - rect.left}px`);
    el.style.setProperty('--magic-y', `${event.clientY - rect.top}px`);
  };

  const sharedClassName = cn(
    'magic-lab-card group relative overflow-hidden rounded-xl border border-slate-200/80 bg-white transition-shadow duration-200 hover:shadow-md dark:border-slate-800 dark:bg-slate-900/90',
    className,
  );

  const inner = (
    <>
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -inset-px opacity-0 transition-opacity duration-300 group-hover:opacity-100"
        style={{
          background:
            'radial-gradient(360px circle at var(--magic-x, 50%) var(--magic-y, 50%), var(--magic-color), transparent 72%)',
        }}
      />
      <div className="relative z-10 h-full">{children}</div>
    </>
  );

  if (as === 'button') {
    return (
      <button
        ref={cardRef}
        onPointerMove={handlePointerMove}
        style={{ '--magic-color': spotlightColor }}
        className={sharedClassName}
        {...props}
      >
        {inner}
      </button>
    );
  }

  return (
    <div
      ref={cardRef}
      onPointerMove={handlePointerMove}
      style={{ '--magic-color': spotlightColor }}
      className={sharedClassName}
      {...props}
    >
      {inner}
    </div>
  );
}

/**
 * Magic UI `animated-grid-pattern` pattern: calm clinical laboratory millimeter
 * grid backdrop with subtle pulsing nodes (disabled when reduced motion is on).
 */
export function AnimatedGridPattern({ className }) {
  const patternId = useId();
  const shouldReduceMotion = useReducedMotion();
  const cells = [
    [2, 1],
    [6, 2],
    [11, 1],
    [15, 3],
    [20, 2],
  ];

  return (
    <svg
      aria-hidden="true"
      className={cn(
        'pointer-events-none absolute inset-0 h-full w-full fill-teal-600/5 stroke-teal-700/[0.07] dark:fill-teal-400/5 dark:stroke-teal-300/[0.06]',
        className,
      )}
    >
      <defs>
        <pattern id={patternId} width="36" height="36" patternUnits="userSpaceOnUse" x="-1" y="-1">
          <path d="M.5 36V.5H36" fill="none" strokeDasharray="2 2" />
        </pattern>
      </defs>
      <rect width="100%" height="100%" strokeWidth="0" fill={`url(#${patternId})`} />
      {!shouldReduceMotion && (
        <svg x="-1" y="-1" className="overflow-visible">
          {cells.map(([col, row], idx) => (
            <Motion.rect
              key={`${col}-${row}`}
              width="35"
              height="35"
              x={col * 36 + 1}
              y={row * 36 + 1}
              fill="currentColor"
              strokeWidth="0"
              initial={{ opacity: 0.08 }}
              animate={{ opacity: [0.08, 0.35, 0.08] }}
              transition={{
                duration: 4.2,
                repeat: Infinity,
                delay: idx * 0.7,
                ease: 'easeInOut',
              }}
            />
          ))}
        </svg>
      )}
    </svg>
  );
}

/**
 * Step-by-step Social Lab Protocol Bar: guides practitioners through the 4
 * clinical social work stages with real runtime metrics at each station.
 */
export function LabProtocolStepper({
  hasCaseText,
  hasFreshResult,
  loading,
  problemsCount = 0,
  filteredCount = 0,
  docsCount = 0,
  reviewedCount = 0,
  zeroAcknowledged = false,
  onJumpToStation,
}) {
  const allReviewed = hasFreshResult && (problemsCount > 0 ? reviewedCount >= problemsCount : zeroAcknowledged);

  const steps = [
    {
      num: '01',
      id: 'station-intake',
      icon: 'edit_note',
      title: 'รับเรื่องและคุ้มครองข้อมูล',
      subtitle: hasCaseText ? 'พร้อมเข้าสู่ด่านคัดกรอง' : 'บันทึกข้อเท็จจริงโดยตัดข้อมูลระบุตัวตน',
      badge: hasCaseText ? 'บันทึกแล้ว' : 'เริ่มต้นที่นี่',
      state: hasCaseText ? 'done' : 'current',
    },
    {
      num: '02',
      id: 'problems-section',
      icon: 'psychology_alt',
      title: 'คัดกรองประเด็น & บริบทปฏิเสธ',
      subtitle: loading
        ? 'กำลังสกัดรหัสและตรวจบริบทจริง…'
        : hasFreshResult
          ? `พบ ${problemsCount} ประเด็น · คัดออก ${filteredCount} รายการ`
          : 'L1 Context Gate + Polarity + L2',
      badge: hasFreshResult ? `${problemsCount} รหัส` : loading ? 'กำลังรัน' : 'รอประมวลผล',
      state: hasFreshResult ? 'done' : hasCaseText ? 'current' : 'pending',
    },
    {
      num: '03',
      id: 'evidence-section',
      icon: 'policy',
      title: 'เชื่อมโยงระเบียบ สิทธิ และแผนดูแล',
      subtitle: hasFreshResult
        ? `หลักฐาน ${docsCount} ชิ้น พร้อมเครื่องมือคัดกรองและแผนบริการ`
        : 'จับคู่ระเบียบกฎหมายและแนวทางปฏิบัติ',
      badge: hasFreshResult ? `${docsCount} หลักฐาน` : 'รอหลักฐาน',
      state: hasFreshResult ? 'done' : 'pending',
    },
    {
      num: '04',
      id: 'audit-finalize-section',
      icon: 'verified_user',
      title: 'ทบทวนวิชาชีพ & ส่งต่อ (HITL)',
      subtitle: hasFreshResult
        ? problemsCount > 0
          ? `ตัดสินใจแล้ว ${reviewedCount}/${problemsCount} รายการ`
          : zeroAcknowledged
            ? 'ยืนยันการตรวจซ้ำกรณีไม่พบรหัสแล้ว'
            : 'รอผู้ปฏิบัติงานยืนยันข้อมูลต้นฉบับ'
        : 'นักสังคมสงเคราะห์ยืนยันก่อนนำไปใช้',
      badge: allReviewed ? 'ครบถ้วน' : hasFreshResult ? 'รอทบทวน' : 'ด่านสุดท้าย',
      state: allReviewed ? 'done' : hasFreshResult ? 'current' : 'pending',
    },
  ];

  return (
    <ol
      aria-label="ลำดับปฏิบัติการ Social Work Lab 4 ขั้นตอน"
      className="mt-5 grid grid-cols-1 gap-2.5 sm:grid-cols-2 xl:grid-cols-4"
    >
      {steps.map((step) => {
        const clickable = Boolean(onJumpToStation) && (step.id === 'station-intake' || hasFreshResult);
        const stateClasses =
          step.state === 'done'
            ? 'border-teal-600/35 bg-teal-50/75 dark:border-teal-400/30 dark:bg-teal-950/35'
            : step.state === 'current'
              ? 'border-slate-900/30 bg-white shadow-sm ring-1 ring-teal-600/25 dark:border-teal-300/40 dark:bg-slate-900'
              : 'border-slate-200/80 bg-white/70 opacity-80 dark:border-slate-800 dark:bg-slate-900/50';

        const pillClasses =
          step.state === 'done'
            ? 'bg-teal-700 text-white dark:bg-teal-400 dark:text-slate-950'
            : step.state === 'current'
              ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-950'
              : 'bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-300';

        return (
          <li key={step.num} className="min-w-0">
            <button
              type="button"
              disabled={!clickable}
              onClick={() => clickable && onJumpToStation(step.id)}
              aria-current={step.state === 'current' ? 'step' : undefined}
              className={cn(
                'flex h-full w-full items-start gap-3 rounded-xl border p-3.5 text-left transition-all',
                stateClasses,
                clickable
                  ? 'cursor-pointer hover:-translate-y-0.5 hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600'
                  : 'cursor-default',
              )}
            >
              <span
                className={cn(
                  'mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-bold tabular-nums',
                  pillClasses,
                )}
              >
                {step.state === 'done' ? '✓' : step.num}
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex flex-wrap items-center justify-between gap-1.5">
                  <strong className="truncate text-xs font-bold text-on-surface">{step.title}</strong>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold tabular-nums text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                    {step.badge}
                  </span>
                </span>
                <small className="mt-1 block text-[11px] leading-relaxed text-on-surface-variant">
                  {step.subtitle}
                </small>
              </span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}

function formatMeasuredSeconds(sec) {
  if (typeof sec !== 'number' || !Number.isFinite(sec) || sec <= 0) return null;
  if (sec < 1) return `ค้นคืนเฉลี่ย ${(sec * 1000).toFixed(0)} ms`;
  return `ค้นคืนเฉลี่ย ${sec.toFixed(1)} s`;
}

/**
 * Task-oriented Lab Execution Mode Picker: lets practitioners choose real speed
 * vs deep verification presets with recorded benchmark timings (never mocked).
 */
export function LabExecutionModePicker({
  selectedFamily,
  selectedMode,
  enableL2,
  onSelectPreset,
  disabled,
  strategyOptions,
  evaluationSummary,
}) {
  const benchmarkRows = evaluationSummary?.benchmark || [];
  const timeByStrategy = Object.fromEntries(
    benchmarkRows
      .filter((row) => row?.strategy && typeof row.retrieval_time === 'number')
      .map((row) => [row.strategy, row.retrieval_time]),
  );
  const l2Models = evaluationSummary?.research_evidence?.l2_model_comparison?.models || [];
  const defaultL2MedianMs = l2Models[0]?.latency_ms?.median_l2;
  const l2ExtraLabel =
    typeof defaultL2MedianMs === 'number' && Number.isFinite(defaultL2MedianMs)
      ? `· L2 แยกวัด มัธยฐาน ${(defaultL2MedianMs / 1000).toFixed(1)} s`
      : '· มีการตรวจบริบท L2 เพิ่มเติม';

  const isAvailable = (strategyId) => {
    if (!Array.isArray(strategyOptions) || !strategyOptions.length) return true;
    const found = strategyOptions.find((item) => item.id === strategyId);
    return found ? found.available !== false : true;
  };

  const presets = [
    {
      id: 'rapid_lexical',
      icon: 'bolt',
      badge: formatMeasuredSeconds(timeByStrategy['h2l-bm25']) || 'ระดับมิลลิวินาที',
      title: 'คัดกรองด่วนหน้างาน',
      subtitle: 'L1 Context Gate + H2L-BM25 (ปิด L2)',
      useCase: 'เหมาะกับรับเรื่องเบื้องต้น ต้องการรหัสปัญหาและระเบียบอ้างอิงทันที',
      family: 'bm25',
      mode: 'enhanced',
      l2: false,
      strategy: 'h2l-bm25',
    },
    {
      id: 'fast_semantic',
      icon: 'travel_explore',
      badge: formatMeasuredSeconds(timeByStrategy['h2l-naive_rag']) || 'เร็วระดับเสี้ยววินาที',
      title: 'ค้นความหมายเร็ว',
      subtitle: 'L1 Context Gate + H2L-Dense (ปิด L2)',
      useCase: 'เหมาะเมื่อข้อความเคสใช้ภาษาพูด ไม่ตรงศัพท์ราชการตรงตัว',
      family: 'dense',
      mode: 'enhanced',
      l2: false,
      strategy: 'h2l-naive_rag',
    },
    {
      id: 'precision_hybrid',
      icon: 'filter_center_focus',
      badge: formatMeasuredSeconds(timeByStrategy['h2l-hybrid']) || 'จัดอันดับ Cross-Encoder',
      title: 'จัดอันดับด้วย Cross-Encoder',
      subtitle: 'L1 Context Gate + H2L-Hybrid (ปิด L2)',
      useCase: 'ใช้ Hybrid และ Cross-Encoder จัดอันดับเอกสาร โดยปิดการตรวจสอบ L2',
      family: 'hybrid',
      mode: 'enhanced',
      l2: false,
      strategy: 'h2l-hybrid',
    },
    {
      id: 'full_clinical_lab',
      icon: 'biotech',
      badge: `${formatMeasuredSeconds(timeByStrategy['h2l-hybrid']) || 'Hybrid'} ${l2ExtraLabel}`,
      title: 'ตรวจสอบบริบทแฝงเต็มรูปแบบ',
      subtitle: 'L1 + L2 LLM Validation + H2L-Hybrid',
      useCase: 'ค่ามาตรฐานงานวิจัย สำหรับเคสกำกวม ปฏิเสธซ้อน หรือมีปัญหาแฝง',
      family: 'hybrid',
      mode: 'enhanced',
      l2: true,
      strategy: 'h2l-hybrid',
    },
  ];

  const activePresetId = presets.find(
    (p) => p.family === selectedFamily && p.mode === selectedMode && p.l2 === Boolean(enableL2),
  )?.id;

  return (
    <div className="mt-4 rounded-xl border border-slate-200/90 bg-slate-50/75 p-3.5 dark:border-slate-800 dark:bg-slate-900/50">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span aria-hidden="true" className="material-symbols-outlined text-[19px] text-teal-700 dark:text-teal-300">
            tune
          </span>
          <span className="text-xs font-bold text-on-surface">
            โหมดปฏิบัติการ Social Lab (เลือกตามความเร่งด่วนของหน้างาน · ประมวลผลจริงทุกโหมด)
          </span>
        </div>
        <span className="text-[11px] text-on-surface-variant">
          เวลาค้นคืนจาก benchmark 101 เคสไม่รวมการตรวจจับปัญหา · เวลา L2 วัดแยก
        </span>
      </div>

      <div className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-2 xl:grid-cols-4" role="group" aria-label="โหมดปฏิบัติการ Social Lab">
        {presets.map((preset) => {
          const active = activePresetId === preset.id;
          const available = isAvailable(preset.strategy);
          return (
            <MagicCard
              key={preset.id}
              as="button"
              type="button"
              disabled={disabled || !available}
              aria-pressed={active}
              onClick={() => onSelectPreset(preset)}
              className={cn(
                'p-3 text-left transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 disabled:cursor-not-allowed disabled:opacity-50',
                active
                  ? 'border-teal-600 bg-teal-50/70 ring-1 ring-teal-600/40 dark:border-teal-400 dark:bg-teal-950/45'
                  : 'border-slate-200/90 bg-white hover:border-teal-600/40 dark:border-slate-800 dark:bg-slate-900',
              )}
            >
              <div className="flex items-start justify-between gap-2">
                <span
                  aria-hidden="true"
                  className={cn(
                    'material-symbols-outlined rounded-lg p-1.5 text-[18px]',
                    active
                      ? 'bg-teal-700 text-white dark:bg-teal-400 dark:text-slate-950'
                      : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200',
                  )}
                >
                  {preset.icon}
                </span>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold tabular-nums text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                  {available ? preset.badge : 'ไม่พร้อม'}
                </span>
              </div>
              <div className="mt-2 text-xs font-bold text-on-surface">{preset.title}</div>
              <div className="mt-0.5 text-[11px] font-medium text-teal-800 dark:text-teal-300">{preset.subtitle}</div>
              <p className="mt-1 text-[11px] leading-snug text-on-surface-variant">{preset.useCase}</p>
            </MagicCard>
          );
        })}
      </div>
    </div>
  );
}

/**
 * Real Stage-1 Triage Snapshot rendered inside `ProcessingCasePanel` while
 * waiting for a slower Cross-Encoder / L2 pass. Displays 100% real data from
 * `POST /analyze/triage` and zero fake progress bars.
 */
export function LiveTriageSnapshotCard({ triagePreview, onAdoptTriage }) {
  if (!triagePreview) return null;
  const problems = Array.isArray(triagePreview.problems) ? triagePreview.problems : [];
  const filtered = Array.isArray(triagePreview.filtered_out) ? triagePreview.filtered_out : [];
  const docs = Array.isArray(triagePreview.retrieved_docs) ? triagePreview.retrieved_docs : [];
  const totalMs = triagePreview.phase_timings_ms?.total;
  const negMarkers = triagePreview.sentence_profile?.negation_markers || [];

  return (
    <div className="relative z-10 mt-4 rounded-xl border border-teal-600/35 bg-teal-50/60 p-4 dark:border-teal-400/30 dark:bg-teal-950/30">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-full bg-teal-700 px-2.5 py-0.5 text-[11px] font-bold text-white dark:bg-teal-400 dark:text-slate-950">
              <span aria-hidden="true" className="material-symbols-outlined text-[14px]">bolt</span>
              Stage 1 เสร็จแล้ว (ผลจริง L1 + H2L-BM25)
            </span>
            {typeof totalMs === 'number' && Number.isFinite(totalMs) && (
              <span className="text-xs font-semibold tabular-nums text-teal-900 dark:text-teal-200">
                ใช้เวลาจริง {totalMs.toFixed(1)} ms
              </span>
            )}
          </div>
          <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">
            ด้านล่างคือผลคัดกรองด่วนจริงจากข้อความเคสนี้ คุณสามารถอ่านประเด็นเบื้องต้นได้ทันทีระหว่างรอผลการตรวจสอบเชิงลึก (Stage 2)
          </p>
        </div>
        {onAdoptTriage && (
          <button
            type="button"
            onClick={() => onAdoptTriage(triagePreview)}
            className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-teal-700/40 bg-white px-3 py-1.5 text-xs font-bold text-teal-800 shadow-sm transition-colors hover:bg-teal-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:border-teal-400/40 dark:bg-slate-900 dark:text-teal-200 dark:hover:bg-slate-800"
          >
            <span aria-hidden="true" className="material-symbols-outlined text-[16px]">check_circle</span>
            ใช้ผลคัดกรองด่วนนี้ทันที
          </button>
        )}
      </div>

      <div className="mt-3 grid gap-3 lg:grid-cols-2">
        <div className="rounded-lg bg-white p-3 dark:bg-slate-900/90">
          <div className="flex items-center justify-between text-xs font-bold text-on-surface">
            <span>รหัสปัญหาที่ผ่านเกณฑ์ L1 ({problems.length})</span>
            <span className="font-normal text-on-surface-variant">คัดออก {filtered.length} · คำปฏิเสธ {negMarkers.length}</span>
          </div>
          {problems.length > 0 ? (
            <ul className="mt-2 flex flex-wrap gap-1.5">
              {problems.slice(0, 6).map((item) => (
                <li
                  key={item.code}
                  className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-800"
                >
                  <strong className="font-bold text-teal-800 dark:text-teal-300">{item.code}</strong>
                  <span className="max-w-[180px] truncate text-on-surface">{item.name}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-xs text-on-surface-variant">ไม่พบรหัสที่ผ่านเกณฑ์ L1 เบื้องต้น (กำลังรอ L2 ตรวจสอบปัญหาแฝง)</p>
          )}
        </div>

        <div className="rounded-lg bg-white p-3 dark:bg-slate-900/90">
          <div className="text-xs font-bold text-on-surface">
            เอกสารและระเบียบที่ค้นคืนด่วนด้วย H2L-BM25 ({docs.length} รายการ)
          </div>
          {docs.length > 0 ? (
            <ul className="mt-2 space-y-1 text-xs text-on-surface-variant">
              {docs.slice(0, 3).map((doc, idx) => (
                <li key={doc.id ?? idx} className="truncate">
                  <strong className="text-on-surface">#{doc.rank ?? idx + 1}</strong> · {doc.title || doc.source || doc.id}
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-xs text-on-surface-variant">ยังไม่พบเอกสารคำตรงในด่านแรก กำลังค้นคืนเชิงความหมายใน Stage 2</p>
          )}
        </div>
      </div>
    </div>
  );
}
