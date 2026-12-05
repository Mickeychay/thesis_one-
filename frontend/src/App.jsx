/* eslint-disable no-unused-vars, no-useless-escape */
import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import ClinicalShell from './components/ClinicalShell.jsx';
import LexicalEvidenceReader from './components/LexicalEvidenceReader.jsx';
import { caseRoleContext, mentionPresentation } from './utils/caseRoleContext.js';
import { CaseComparisonVisuals, CaseOperationalProfile } from './components/PerformanceLandscape3D.jsx';
import { AuthProvider, useAuth } from './auth/AuthContext.jsx';
import { AuthRouter } from './auth/AuthRouter.jsx';
import { UserMenu } from './auth/components/UserMenu.jsx';
import { workspaceFromHash, workspaceFromLocation } from './utils/workspaceNavigation.js';
import { recordedNumber } from './utils/recordedMetrics.js';
import { codingPresentation, detectorScore, lexicalEvidenceCount, taxonomyWeight } from './services/clinicalFinding.js';
import { buildEvidenceNodeList, evidenceDocument, selectedProjectedNode } from './services/evidenceNodes.js';
import { matchesAnalysisInputs } from './utils/analysisIdentity.js';
import { isDegradedAnalysis } from './utils/analysisStatus.js';
import { createLatestRequestScope } from './utils/latestRequest.js';
import ResearchEvidence from './pages/ResearchEvidence.jsx';
import {
  AnimatedGridPattern,
  BlurFade,
  LabExecutionModePicker,
  LabProtocolStepper,
  LiveTriageSnapshotCard,
} from './components/magicui/SocialLabPrimitives.jsx';

const VisualizationDashboard = lazy(() => import('./pages/VisualizationDashboard.jsx'));

const configuredApiBase = import.meta.env.VITE_API_BASE_URL?.trim();
const API_BASE_URL = (configuredApiBase || (import.meta.env.DEV ? '/api' : '')).replace(/\/$/, '');
const REQUEST_TIMEOUT_MS = 120000;
const DOC_SCALING_OPTIONS = [5, 10, 15, 20];
const DEFAULT_DOC_TOP_K = 15;
const DEFAULT_L2_MODEL = 'h2l/typhoon2-8b-instruct:latest';
const SAMPLE_CASE = 'เด็กหญิงถูกแม่ดุด่าเป็นประจำ ครอบครัวรายได้น้อย เครียดมากและไม่อยากไปโรงเรียน';
const PUBLIC_DEMO_MODE = import.meta.env.VITE_PUBLIC_DEMO === 'true';

const DEFAULT_STRATEGY_PAIRS = [
  { family: 'bm25', label: 'BM25', baseline: 'bm25_only', enhanced: 'h2l-bm25', description: 'ค้นจากคำตรงและคำใกล้เคียง' },
  { family: 'dense', label: 'Dense / Naive RAG', baseline: 'naive_rag', enhanced: 'h2l-naive_rag', description: 'ค้นด้วย embedding อย่างเดียว' },
  { family: 'hyde', label: 'HyDE', baseline: 'hyde', enhanced: 'h2l-hyde', description: 'ใช้ hypothetical document ก่อนค้น' },
  { family: 'hybrid', label: 'Hybrid', baseline: 'basic', enhanced: 'h2l-hybrid', description: 'รวม BM25 + embedding + rerank' },
];

const STRATEGY_LOOKUP = DEFAULT_STRATEGY_PAIRS.reduce((acc, pair) => {
  acc[pair.baseline] = { family: pair.family, familyLabel: pair.label, role: 'baseline', label: `${pair.label} Baseline`, shortLabel: pair.label };
  acc[pair.enhanced] = { family: pair.family, familyLabel: pair.label, role: 'h2l', label: `${pair.label} + H2L`, shortLabel: `H2L ${pair.label}` };
  return acc;
}, {});

const emptyResult = {
  status: 'empty',
  mode: 'runtime-rag-h2l',
  requested_strategy: 'h2l-hybrid',
  top_k: DEFAULT_DOC_TOP_K,
  doc_scaling: { selected_top_k: DEFAULT_DOC_TOP_K, options: DOC_SCALING_OPTIONS },
  case_description: '',
  severity_level: 'NOT_ASSESSED',
  problems: [],
  filtered_out: [],
  tools: [],
  metrics: { type: 'case_operational_metrics', avg_confidence: 0, problems_found: 0, candidate_count: 0, accepted_count: 0, filtered_count: 0, retrieved_docs_count: 0, ground_truth_metrics_available: false },
  score_components: [],
  detection_info: {
    l1_count: 0,
    l2_count: 0,
    final_count: 0,
    filtered_count: 0,
    l2_requested: true,
    l2_ready: false,
    l2_applied: false,
    conflicts: {},
    needs_l2_validation: [],
    ambiguity_summary: {
      label: 'Review Load',
      count: 0,
      level: 'low',
      review_codes: [],
      review_count: 0,
      conflict_codes: [],
      conflict_code_count: 0,
      conflict_links: 0,
      needs_validation_count: 0,
      l1_filtered_count: 0,
      interpretation: '',
    },
  },
  candidate_trace: { candidates: [], filter_reasons: [], candidate_count: 0, final_accepted: 0, filtered_out: 0 },
  candidates: [],
  filter_reasons: [],
  retrieved_docs: [],
  retrieved_docs_count: 0,
  retrieval_trace: { errors: [], docs_returned: 0 },
  h2l_scoring_trace: [],
  keyword_analysis: { total_keywords: 0, unique_keywords: [], rows: [], filtered_out: [] },
  sentence_profile: {
    length: 0,
    length_category: 'short',
    negation_markers: [],
    actors: [],
    actor_roles: { agents: [], targets: [], actions: [], voice: 'active', relation_summary: '', mentions: [] },
    has_negation: false,
  },
  polarity_effect: { rows: [], interpretation: '' },
  vector_space: { nodes: [], edges: [], projection: 'not-generated', note: 'Run analysis after runtime is ready.' },
  detection_flow: { steps: [], filtered_count: 0, phase_timings_ms: {} },
  runtime_status: { status: 'loading', stage: 'not-started', components: {}, errors: [] },
};

const navItems = [
  { id: 'analysis', label: 'ทบทวนเคส', description: 'ประเมินและทบทวนผลของเคส', icon: 'clinical_notes', group: 'case', groupLabel: 'เคสปัจจุบัน' },
  { id: 'explainability', label: 'เหตุผลของเคส', description: 'ข้อความ บทบาท และหลักฐานที่เชื่อมโยง', icon: 'manage_search', group: 'case', groupLabel: 'เคสปัจจุบัน' },
  { id: 'case-visualizations', label: 'กราฟและรายละเอียดเคส', description: 'เปิดดูค่าจากการประเมินครั้งนี้', icon: 'insert_chart', group: 'case', groupLabel: 'เคสปัจจุบัน' },
  { id: 'visualizations', label: 'ภาพรวมผลของระบบ', description: 'เปรียบเทียบโมเดลและสำรวจมาตรวัด', icon: 'monitoring', group: 'system', groupLabel: 'ระบบ' },
  { id: 'evaluation', label: 'หลักฐานงานวิจัย', description: 'ข้อค้นพบ วิธีทดลอง และแหล่งอ้างอิง', icon: 'menu_book', group: 'system', groupLabel: 'ระบบ' },
];

const explainabilityTabs = [
  { id: 'keywords', label: 'บริบทภาษา', icon: 'biotech' },
  { id: 'pipeline', label: 'ลำดับการวิเคราะห์', icon: 'account_tree' },
  { id: 'vectors', label: 'แผนที่หลักฐาน', icon: 'hub' },
];

const FINDING_REVIEW_OPTIONS = [
  { id: 'accepted', label: 'รับไว้', icon: 'check_circle', tone: 'emerald' },
  { id: 'review', label: 'ต้องทบทวน', icon: 'help', tone: 'amber' },
  { id: 'excluded', label: 'ไม่นำไปใช้', icon: 'block', tone: 'slate' },
];

function formatPercent(value) {
  const number = recordedNumber(value);
  return number === null ? '—' : `${(number * 100).toFixed(1)}%`;
}

function formatNumber(value, digits = 3) {
  const number = recordedNumber(value);
  return number === null ? '—' : number.toFixed(digits);
}

function formatDetectorScore(value) {
  return formatNumber(detectorScore({ confidence: value }));
}

function formatDurationMs(value) {
  const duration = Number(value);
  if (!Number.isFinite(duration) || duration <= 0) return 'n/a';
  if (duration < 1000) return `${duration >= 100 ? duration.toFixed(0) : duration.toFixed(1)} ms`;
  return `${(duration / 1000).toFixed(duration >= 10000 ? 1 : 2)} s`;
}

function strategyDisplayName(strategy) {
  const meta = STRATEGY_LOOKUP[strategy];
  if (meta?.shortLabel) return meta.shortLabel;
  if (!strategy) return 'Unknown';
  return String(strategy).replaceAll('_', ' ');
}

function problemCodeGroup(code) {
  const value = String(code || '').trim();
  const match = value.match(/^(\d{2})/);
  if (match) return match[1];
  if (value.startsWith('F')) return 'F';
  if (value.startsWith('T')) return 'T';
  if (value.startsWith('X')) return 'X';
  if (value.startsWith('Z')) return 'Z';
  return 'other';
}

function problemCodeGroupLabel(group) {
  if (!group || group === 'other') return 'Other';
  return String(group).toUpperCase();
}

function problemSourceMeta(source) {
  if (source === 'detected') {
    return {
      label: 'System-detected problems',
      shortLabel: 'detected',
      meaning: 'ใช้ปัญหาที่ระบบตรวจพบเองจากข้อความจริง เป็นผลหลักแบบ end-to-end',
    };
  }
  if (source === 'gold') {
    return {
      label: 'Reference problems',
      shortLabel: 'reference',
      meaning: 'ใช้ปัญหาอ้างอิงจาก ground truth เพื่อดูศักยภาพสูงสุดของ retriever',
    };
  }
  return {
    label: String(source || 'unknown'),
    shortLabel: String(source || 'unknown'),
    meaning: 'ยังไม่มีคำอธิบายสำหรับ source นี้',
  };
}

function severityStyle(severity) {
  const value = Number(severity || 1);
  if (value >= 4) return { label: 'High', soft: 'bg-red-50 dark:bg-red-950/40', chip: 'bg-red-600 text-white', line: 'border-red-500', node: '#ef4444' };
  if (value === 3) return { label: 'Moderate', soft: 'bg-yellow-50 dark:bg-yellow-950/40', chip: 'bg-yellow-500 text-slate-950', line: 'border-yellow-400', node: '#facc15' };
  return { label: 'Low', soft: 'bg-green-50 dark:bg-green-950/40', chip: 'bg-green-600 text-white', line: 'border-green-500', node: '#10b981' };
}

function metricBackground(value, invert = false) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return 'bg-surface-container-lowest';
  const number = Math.max(0, Math.min(1, Number(value)));
  const score = invert ? 1 - number : number;
  if (score >= 0.7) return 'bg-green-50 dark:bg-green-950/40';
  if (score >= 0.4) return 'bg-yellow-50 dark:bg-yellow-950/40';
  return 'bg-red-50 dark:bg-red-950/40';
}

function statusTone(status) {
  if (status === 'ready' || status === 'ok' || status === 'live') return 'live';
  if (status === 'degraded' || status === 'warning') return 'warning';
  if (status === 'error' || status === 'failed') return 'error';
  return 'neutral';
}

function StatusBadge({ label, tone = 'neutral' }) {
  const toneClass = {
    live: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-200',
    warning: 'bg-amber-100 text-amber-900 dark:bg-amber-950/60 dark:text-amber-200',
    error: 'bg-red-100 text-red-800 dark:bg-red-950/60 dark:text-red-200',
    neutral: 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300',
  }[tone] || 'bg-surface-container-high text-on-surface-variant';

  return <span className={`inline-flex min-h-6 items-center rounded-full px-2.5 py-1 text-xs font-semibold leading-none ${toneClass}`}>{label}</span>;
}

function MetricTile({ label, value, hint, tone = 'bg-surface-container-lowest', onClick }) {
  const isClickable = Boolean(onClick);
  const Tile = isClickable ? 'button' : 'div';
  return (
    <Tile
      className={`workspace-metric group min-h-[116px] w-full rounded-lg p-4 text-left transition-all duration-200 ${tone} ${
        isClickable ? 'cursor-pointer hover:scale-[1.02] hover:shadow-md active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600' : ''
      }`}
      onClick={onClick}
      type={isClickable ? 'button' : undefined}
      title={hint ? `${hint}${isClickable ? ' (คลิกเพื่อไปยังส่วนนี้)' : ''}` : label}
    >
      <div className="flex items-center justify-between gap-1">
        <div className="text-xs font-semibold text-on-surface-variant group-hover:text-teal-700 dark:group-hover:text-teal-300">{label}</div>
        {isClickable && (
          <span aria-hidden="true" className="material-symbols-outlined text-[18px] text-slate-400 transition-transform group-hover:translate-y-0.5 group-hover:text-teal-600 dark:group-hover:text-teal-400">
            south
          </span>
        )}
      </div>
      <div className="mt-2 font-headline text-2xl font-bold tabular-nums text-on-surface">{value}</div>
      {hint && <div className="mt-1 text-xs leading-relaxed text-on-surface-variant">{hint}</div>}
    </Tile>
  );
}

function SegmentedBar({ value, tone = 'teal' }) {
  const filled = Math.max(0, Math.min(10, Math.round((Number(value) || 0) * 10)));
  const fillClass = tone === 'error' ? 'bg-error' : tone === 'warning' ? 'bg-yellow-400' : 'bg-teal-500';
  return (
    <div className="flex h-1.5 gap-1.5">
      {Array.from({ length: 10 }, (_, index) => (
        <div key={index} className={`flex-1 rounded-sm ${index < filled ? fillClass : 'bg-surface-container-highest/60'}`} />
      ))}
    </div>
  );
}

async function fetchJson(path, options = {}, timeoutMs = REQUEST_TIMEOUT_MS) {
  const controller = new AbortController();
  const externalSignal = options.signal;
  const forwardAbort = () => controller.abort(externalSignal?.reason);
  if (externalSignal) {
    if (externalSignal.aborted) controller.abort(externalSignal.reason);
    else externalSignal.addEventListener('abort', forwardAbort, { once: true });
  }
  const timeoutId = window.setTimeout(() => controller.abort(new DOMException('Request timeout', 'TimeoutError')), timeoutMs);
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, { ...options, signal: controller.signal });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = data?.detail;
      const message = typeof detail === 'string' ? detail : detail?.message || data?.message || `API returned ${response.status}`;
      const error = new Error(message);
      error.payload = data;
      throw error;
    }
    return data;
  } finally {
    window.clearTimeout(timeoutId);
    if (externalSignal) externalSignal.removeEventListener('abort', forwardAbort);
  }
}

function problemInterpretation(problem) {
  const severity = taxonomyWeight(problem);
  const confidence = detectorScore(problem);
  const keywords = (problem.matched_keywords || []).join(', ') || 'ไม่พบ keyword ตรง';
  const risk = severity === null ? 'ยังไม่มีน้ำหนักรหัสใน taxonomy' : `น้ำหนักรหัสใน taxonomy ${severity}/5 ไม่ใช่ผลวัดความเสี่ยงทางคลินิก`;
  const confidenceText = confidence === null ? 'ไม่มีคะแนน detector ที่บันทึก' : `คะแนน detector ${formatNumber(confidence)} ยังไม่ใช่ความน่าจะเป็นทางคลินิกที่ผ่านการสอบเทียบ`;
  return `${risk}; ${confidenceText}; keyword หลัก: ${keywords}`;
}

function resultInterpretation(result) {
  const problems = result.problems || [];
  if (!problems.length) return 'ระบบไม่พบประเด็นที่ผ่านเกณฑ์จากข้อความที่ให้ ผลนี้ไม่ใช่การยืนยันว่าปลอดภัย ผู้ปฏิบัติงานยังต้องตรวจข้อมูลต้นฉบับ บริบทความเสี่ยง และข้อมูลที่อาจยังไม่ได้บันทึก';
  const high = problems.filter((item) => taxonomyWeight(item) >= 4).length;
  const moderate = problems.filter((item) => taxonomyWeight(item) === 3).length;
  const docs = result.retrieved_docs_count ?? result.retrieved_docs?.length;
  return `พบประเด็นที่ระบบเชื่อมโยง ${problems.length} รายการ น้ำหนัก taxonomy ≥ 4 จำนวน ${high} รายการ และน้ำหนัก 3 จำนวน ${moderate} รายการ มีเอกสารที่ค้นคืน ${docs ?? 'ไม่ระบุจำนวน'} รายการ ผลนี้ใช้สนับสนุนการทบทวน ไม่ใช่คะแนนอาการหรือการยืนยันการวินิจฉัย`;
}

function tokenizeCaseText(text, lexicalTokens) {
  if (!text) return [];
  const matches = [];
  lexicalTokens
    .filter((token) => token.value)
    .sort((a, b) => {
      const leftHasSpan = Number.isInteger(a.start) && Number.isInteger(a.end) && a.end > a.start;
      const rightHasSpan = Number.isInteger(b.start) && Number.isInteger(b.end) && b.end > b.start;
      const priority = { agent: 0, target: 1, action: 2, negation: 3, keyword: 4 };
      if (leftHasSpan && rightHasSpan) {
        return (priority[a.type] ?? 9) - (priority[b.type] ?? 9)
          || (b.end - b.start) - (a.end - a.start)
          || a.start - b.start;
      }
      if (leftHasSpan !== rightHasSpan) return leftHasSpan ? -1 : 1;
      return (priority[a.type] ?? 9) - (priority[b.type] ?? 9)
        || b.value.length - a.value.length;
    })
    .forEach((token) => {
      const hasExplicitSpan = Number.isInteger(token.start) && Number.isInteger(token.end) && token.end > token.start;
      if (hasExplicitSpan) {
        const overlaps = matches.some((match) => token.start < match.end && token.end > match.start);
        if (!overlaps) matches.push({ ...token });
        return;
      }

      let start = text.indexOf(token.value);
      while (start >= 0) {
        const end = start + token.value.length;
        const overlaps = matches.some((match) => start < match.end && end > match.start);
        if (!overlaps) matches.push({ ...token, start, end });
        start = text.indexOf(token.value, end);
      }
    });
  matches.sort((a, b) => a.start - b.start);

  const parts = [];
  let cursor = 0;
  matches.forEach((match) => {
    if (match.start > cursor) parts.push({ type: 'plain', value: text.slice(cursor, match.start), start: cursor, end: match.start });
    parts.push({ ...match, value: text.slice(match.start, match.end) });
    cursor = match.end;
  });
  if (cursor < text.length) parts.push({ type: 'plain', value: text.slice(cursor), start: cursor, end: text.length });
  return parts;
}

function spanOverlaps(leftStart, leftEnd, rightStart, rightEnd) {
  return leftStart < rightEnd && rightStart < leftEnd;
}

function findAllSpanOccurrences(text, needle) {
  if (!text || !needle) return [];
  const spans = [];
  let start = text.indexOf(needle);
  while (start >= 0) {
    spans.push({ start, end: start + needle.length });
    start = text.indexOf(needle, start + needle.length);
  }
  return spans;
}

function RuntimeBanner({ runtimeStatus, onRefresh }) {
  const status = runtimeStatus?.status || 'loading';
  const components = runtimeStatus?.components || {};
  const loadedCount = Object.values(components).filter(Boolean).length;
  const totalCount = Object.keys(components).length;
  const errors = runtimeStatus?.errors || [];
  const isLoading = status === 'loading';
  const [expandedOverride, setExpandedOverride] = useState(null);
  const detailsVisible = expandedOverride ?? status === 'error';
  const percent = totalCount ? Math.round((loadedCount / totalCount) * 100) : status === 'ready' ? 100 : 0;
  const statusMeta = {
    ready: {
      icon: 'verified',
      title: 'ระบบพร้อมสำหรับการวิเคราะห์',
      detail: 'โมเดล ดัชนีเอกสาร และระบบค้นคืนข้อมูลพร้อมใช้งาน',
      tone: 'live',
    },
    degraded: {
      icon: 'warning',
      title: 'ระบบทำงานในโหมดจำกัด',
      detail: 'บางองค์ประกอบไม่พร้อม ระบบจะระบุวิธีที่ใช้จริงในผลลัพธ์',
      tone: 'warning',
    },
    loading: {
      icon: 'progress_activity',
      title: 'กำลังเตรียมระบบวิเคราะห์',
      detail: 'กำลังโหลดโมเดลและดัชนีเอกสาร',
      tone: 'neutral',
    },
    error: {
      icon: 'error',
      title: 'ไม่สามารถเชื่อมต่อระบบวิเคราะห์',
      detail: 'ตรวจสอบ backend หรือกดตรวจสอบระบบอีกครั้ง',
      tone: 'error',
    },
  }[status] || {
    icon: 'info',
    title: 'สถานะระบบไม่ทราบค่า',
    detail: runtimeStatus?.stage || 'กรุณาตรวจสอบระบบ',
    tone: 'neutral',
  };

  return (
    <section className="mb-5 overflow-hidden rounded-lg border border-slate-200/80 bg-white dark:border-slate-800 dark:bg-slate-900/60" aria-label="สถานะระบบวิเคราะห์">
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-5">
        <div className="flex min-w-0 items-center gap-3">
          <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg ${status === 'error' ? 'bg-red-50 text-red-600 dark:bg-red-950/50 dark:text-red-300' : status === 'degraded' ? 'bg-amber-50 text-amber-600 dark:bg-amber-950/50 dark:text-amber-300' : 'bg-teal-50 text-teal-700 dark:bg-teal-950/50 dark:text-teal-300'}`}>
            <span aria-hidden="true" className={`material-symbols-outlined text-[21px] ${isLoading ? 'animate-spin' : ''}`}>{statusMeta.icon}</span>
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="truncate text-sm font-semibold text-on-surface">{statusMeta.title}</h2>
              <StatusBadge label={runtimeStatus?.l2_ready ? 'L2 พร้อม' : 'L2 ไม่พร้อม'} tone={runtimeStatus?.l2_ready ? 'live' : 'warning'} />
            </div>
            <p className="mt-0.5 truncate text-xs text-on-surface-variant">{statusMeta.detail}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            aria-label="ตรวจสอบสถานะระบบอีกครั้ง"
            className="flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-semibold text-slate-600 transition-colors hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-slate-300 dark:hover:bg-slate-800"
            onClick={onRefresh}
            type="button"
          >
            <span aria-hidden="true" className={`material-symbols-outlined text-[19px] ${isLoading ? 'animate-spin' : ''}`}>sync</span>
            <span className="hidden sm:inline">ตรวจสอบอีกครั้ง</span>
          </button>
          <button
            aria-expanded={detailsVisible}
            className="flex h-11 w-11 items-center justify-center rounded-lg text-slate-500 transition-colors hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-slate-300 dark:hover:bg-slate-800"
            onClick={() => setExpandedOverride(!detailsVisible)}
            type="button"
          >
            <span aria-hidden="true" className={`material-symbols-outlined transition-transform ${detailsVisible ? 'rotate-180' : ''}`}>expand_more</span>
            <span className="sr-only">{detailsVisible ? 'ซ่อนรายละเอียดระบบ' : 'แสดงรายละเอียดระบบ'}</span>
          </button>
        </div>
      </div>

      {isLoading && (
        <div className="h-1 bg-slate-100 dark:bg-slate-800">
          <div className="h-1 bg-teal-600 transition-[width] duration-300" style={{ width: `${percent}%` }} />
        </div>
      )}

      {detailsVisible && (
        <div className="border-t border-slate-200/80 bg-slate-50/70 px-4 py-4 dark:border-slate-800 dark:bg-slate-950/30 sm:px-5">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {Object.entries(components).map(([name, ready]) => (
              <div className="flex items-center justify-between gap-3 rounded-lg bg-white px-3 py-2.5 text-sm dark:bg-slate-900" key={name}>
                <span className="truncate font-medium text-on-surface">{name.replaceAll('_', ' ')}</span>
                <span aria-hidden="true" className={`material-symbols-outlined text-[18px] ${ready ? 'text-emerald-600 dark:text-emerald-300' : 'text-amber-500'}`}>{ready ? 'check_circle' : 'pending'}</span>
              </div>
            ))}
            {!Object.keys(components).length && <div className="text-sm text-on-surface-variant">ยังไม่ได้รับรายละเอียดองค์ประกอบจาก runtime</div>}
          </div>
          <div className="mt-3 flex flex-wrap gap-2 text-xs text-on-surface-variant">
            <span>Stage: <strong className="text-on-surface">{runtimeStatus?.stage || 'unknown'}</strong></span>
            <span>พร้อม {loadedCount}/{totalCount || 0} องค์ประกอบ</span>
          </div>
          {errors.length > 0 && (
            <div className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-950 dark:bg-amber-950/40 dark:text-amber-100" role="alert">
              <div className="font-semibold">รายละเอียดที่ต้องตรวจสอบ</div>
              <ul className="mt-2 space-y-1">
                {errors.slice(0, 4).map((item, index) => (
                  <li key={`${item.component}-${index}`}><strong>{item.component}:</strong> {item.message}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

function StrategySelector({ pairs, strategyOptions, selectedFamily, setSelectedFamily, selectedMode, setSelectedMode, selectedStrategy, enableL2, setEnableL2, disabled }) {
  const selectedPair = pairs.find((pair) => pair.family === selectedFamily) || pairs[0];

  const getOptionStatus = (id) => {
    if (!strategyOptions) return { available: true };
    return strategyOptions.find(opt => opt.id === id) || { available: true };
  };

  return (
    <fieldset className="rounded-lg bg-white p-4 dark:bg-slate-900/70 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <legend className="font-headline text-base font-semibold text-on-surface">วิธีค้นคืนข้อมูล</legend>
          <p className="mt-1 text-sm text-on-surface-variant">เลือกเฉพาะเมื่อทำการเปรียบเทียบเชิงวิจัย</p>
        </div>
        <StatusBadge label={selectedStrategy} tone={selectedMode === 'enhanced' ? 'live' : 'neutral'} />
      </div>

      <div className="mt-4 grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
        {pairs.map((pair) => {
          const baselineStatus = getOptionStatus(pair.baseline);
          const enhancedStatus = getOptionStatus(pair.enhanced);
          const isFamilyAvailable = baselineStatus.available || enhancedStatus.available;
          const isActive = pair.family === selectedFamily;
          return (
            <button
              aria-pressed={isActive}
              className={`min-h-12 rounded-lg border px-3 py-2.5 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 ${
                isActive
                  ? 'border-teal-600 bg-teal-50 text-teal-900 dark:bg-teal-950/40 dark:text-teal-100'
                  : 'border-slate-200 bg-slate-50 text-on-surface hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800/70 dark:hover:bg-slate-800'
              }`}
              disabled={disabled || !isFamilyAvailable}
              key={pair.family}
              onClick={() => setSelectedFamily(pair.family)}
              type="button"
            >
              <span className="block text-sm font-semibold">{pair.label}</span>
              <span className="mt-0.5 block line-clamp-1 text-xs text-on-surface-variant">{isFamilyAvailable ? pair.description : 'ไม่พร้อมใน runtime ปัจจุบัน'}</span>
            </button>
          );
        })}
      </div>

      <div className="mt-5 grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(260px,0.7fr)] lg:items-start">
        <div>
          <div className="mb-2 text-sm font-semibold text-on-surface">ระดับการประมวลผล</div>
          <div className="inline-grid w-full grid-cols-2 rounded-lg bg-slate-100 p-1 dark:bg-slate-800 sm:w-auto sm:min-w-[360px]" role="group" aria-label="ระดับการประมวลผล">
            {[
              // "Baseline" is the retrieval baseline for the selected family
              // (bm25_only / naive_rag / hyde / basic). Note it is NOT the same
              // condition as the thesis's "L1-only" ablation arm: the API sets
              // baseline_mode=True for these strategies, which re-admits
              // L1-filtered candidates and skips the 0.25 confidence floor in
              // order to show raw keyword-matching capability. The subtitle
              // below says so, because reading it as "L1-only" would make the
              // demo look inconsistent with Table 4.13.
              {
                id: 'baseline',
                label: 'Baseline (ไม่มี H2L)',
                hint: 'จับคู่คำสำคัญแบบดิบ ไม่ใช่เงื่อนไข L1-only ในตารางที่ 4.13',
                strategy: selectedPair?.baseline,
              },
              {
                id: 'enhanced',
                label: 'H2L Enhanced',
                hint: 'L1 + context gate + H2L scoring (เปิด L2 ได้)',
                strategy: selectedPair?.enhanced,
              },
            ].map((mode) => {
              const optionStatus = getOptionStatus(mode.strategy);
              const active = selectedMode === mode.id;
              return (
                <button
                  aria-pressed={active}
                  className={`min-h-11 rounded-md px-3 py-2 text-sm font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 ${active ? 'bg-white text-[#0f766e] shadow-sm dark:bg-slate-700 dark:text-teal-200' : 'text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white'}`}
                  disabled={disabled || !optionStatus.available}
                  key={mode.id}
                  onClick={() => setSelectedMode(mode.id)}
                  title={mode.hint}
                  type="button"
                >
                  <span className="block">{mode.label}</span>
                  <span className="mt-0.5 block truncate text-xs font-normal opacity-70">{mode.strategy}</span>
                  <span className="mt-0.5 block text-[11px] font-normal leading-tight opacity-60">{mode.hint}</span>
                </button>
              );
            })}
          </div>
        </div>

        <label className={`flex min-h-14 items-center justify-between gap-4 rounded-lg bg-slate-50 px-3 py-2.5 dark:bg-slate-800/70 ${disabled || selectedMode === 'baseline' ? 'opacity-55' : ''}`}>
          <span className="flex min-w-0 items-center gap-3">
            <span aria-hidden="true" className="material-symbols-outlined shrink-0 text-[20px] text-teal-600 dark:text-teal-300">verified_user</span>
            <span className="min-w-0">
              <span className="block text-sm font-semibold text-on-surface">ตรวจสอบเชิงความหมาย L2</span>
              <span className="mt-0.5 block text-xs text-on-surface-variant">{selectedMode === 'baseline' ? 'ปิดในโหมด Baseline' : 'เพิ่มการตรวจบริบทโดยโมเดลภาษา'}</span>
            </span>
          </span>
          <span className="relative inline-flex shrink-0 items-center">
            <input
              aria-label="เปิดการตรวจสอบเชิงความหมาย L2"
              checked={enableL2 && selectedMode !== 'baseline'}
              className="peer sr-only"
              disabled={disabled || selectedMode === 'baseline'}
              name="enable-l2"
              onChange={(event) => setEnableL2(event.target.checked)}
              type="checkbox"
            />
            <span className="h-6 w-11 rounded-full bg-slate-300 after:absolute after:left-0.5 after:top-0.5 after:h-5 after:w-5 after:rounded-full after:bg-white after:transition-transform after:content-[''] peer-checked:bg-teal-600 peer-checked:after:translate-x-5 peer-focus-visible:ring-2 peer-focus-visible:ring-teal-600 peer-focus-visible:ring-offset-2" />
          </span>
        </label>
      </div>
    </fieldset>
  );
}


function L2ModelSelector({ disabled, enabled, modelOptions, onChange, value }) {
  const selected = modelOptions.find((option) => option.id === value);
  const controlDisabled = disabled || !enabled;

  return (
    <section className={`rounded-lg bg-white p-4 dark:bg-slate-900/70 sm:p-5 ${controlDisabled ? 'opacity-60' : ''}`} aria-labelledby="l2-model-label">
      <div className="grid gap-3 lg:grid-cols-[minmax(0,0.9fr)_minmax(260px,1.1fr)] lg:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-sm font-semibold text-on-surface" id="l2-model-label">โมเดลอ่านบริบท L2</h2>
            {selected && <StatusBadge label={selected.available ? 'พร้อมใช้' : 'ไม่พร้อม'} tone={selected.available ? 'live' : 'warning'} />}
          </div>
          <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">เปลี่ยนเฉพาะ semantic validation โดย embedding, reranker และสูตร H2L คงเดิม</p>
        </div>
        <div>
          <label className="sr-only" htmlFor="l2-model-select">เลือกโมเดลอ่านบริบท L2</label>
          <select
            aria-describedby="l2-model-detail"
            className="min-h-12 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base font-semibold text-on-surface focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20 disabled:cursor-not-allowed dark:border-slate-700 dark:bg-slate-950"
            disabled={controlDisabled}
            id="l2-model-select"
            onChange={(event) => onChange(event.target.value)}
            value={value}
          >
            {modelOptions.map((option) => (
              <option disabled={!option.available} key={option.id} value={option.id}>
                {option.label}{option.default ? ' (ค่าเริ่มต้น)' : ''}{option.available ? '' : ' - ไม่พร้อม'}
              </option>
            ))}
          </select>
          <p className="mt-2 text-xs text-on-surface-variant" id="l2-model-detail">
            {selected ? `${selected.parameters || 'N/A'} · ${selected.size_gb ? `${selected.size_gb.toFixed(2)} GiB` : 'ไม่ระบุขนาด'} · ${selected.detail}` : 'กำลังอ่านรายการโมเดลจาก runtime'}
          </p>
        </div>
      </div>
    </section>
  );
}


function DocScalingSelector({ value, onChange, disabled }) {
  const currentLabel = `ขอเอกสารสูงสุด ${value} รายการ`;

  return (
    <div className="rounded-lg bg-white px-4 py-4 dark:bg-slate-900/70">
      <div className="grid gap-3 lg:grid-cols-[minmax(170px,0.9fr)_minmax(280px,1.6fr)_auto] lg:items-center">
        <div className="min-w-0">
          <div className="text-sm font-semibold text-on-surface">จำนวนหลักฐานที่ค้นคืน (Top-K)</div>
          <p className="mt-0.5 text-xs text-on-surface-variant">จำนวนเอกสารที่ร้องขอ ไม่ใช่เกณฑ์คัดกรองทางคลินิก</p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {DOC_SCALING_OPTIONS.map((option) => {
            const isActive = option === Number(value);
            return (
              <button
                aria-pressed={isActive}
                className={`min-h-10 flex-1 min-w-[48px] rounded-lg px-2 py-1.5 text-center text-xs font-bold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 ${isActive ? 'bg-teal-600 text-white shadow-md' : 'bg-surface-container-low text-on-surface hover:bg-surface-container-high'}`}
                disabled={disabled}
                key={option}
                onClick={() => onChange(option)}
                type="button"
              >
                Top {option}
              </button>
            );
          })}
        </div>

        <div className="flex items-center justify-between gap-2 lg:justify-end">
          <div className="rounded-lg bg-[#0d2734] px-3 py-2 text-right text-white shadow-sm">
            <span className="font-headline text-lg font-bold leading-none">Top {value}</span>
          </div>
          <div className="hidden min-w-[120px] text-xs lg:block">
            <div className="font-semibold text-on-surface">{currentLabel}</div>
            <div className="text-on-surface-variant">ใช้กับเคสนี้</div>
          </div>
        </div>
      </div>
    </div>
  );
}

function ProblemCard({ active, disabled, onFocus, onReviewChange, problem, reviewState = 'pending' }) {
  const severity = taxonomyWeight(problem);
  const confidence = detectorScore(problem);
  const coding = codingPresentation(problem);
  const tone = severity === null ? { soft: 'bg-slate-100 dark:bg-slate-800', line: 'border-slate-400' } : severityStyle(severity);
  const isL2 = String(problem.detection_level || 'L1').includes('L2') || String(problem.detection_level || 'L1').includes('Implicit');
  const reviewTone = problem.review_tone || (problem.review_status === 'confirmed' ? 'live' : problem.review_status === 'filtered' ? 'neutral' : 'warning');
  const reviewLabel = problem.review_status === 'confirmed'
    ? 'ระบบพบหลักฐานสนับสนุน'
    : problem.review_status === 'filtered'
      ? 'ระบบไม่นำไปใช้'
      : problem.review_label || 'ต้องให้ผู้ปฏิบัติงานทบทวน';
  const [expanded, setExpanded] = useState(false);

  const toggleExpanded = () => {
    setExpanded((value) => !value);
    onFocus?.(problem.code);
  };

  return (
    <article className={`overflow-hidden rounded-lg border-l-4 ${tone.line} bg-white shadow-sm shadow-slate-900/5 transition-shadow dark:bg-slate-900 ${active ? 'ring-2 ring-teal-500/60 ring-offset-2 ring-offset-surface-container-low' : ''}`}>
      <button
        aria-expanded={expanded}
        className="flex min-h-[112px] w-full items-start justify-between gap-4 p-4 text-left transition-colors hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-teal-600 dark:hover:bg-slate-800/70 sm:p-5"
        onClick={toggleExpanded}
        type="button"
      >
        <span className="flex min-w-0 gap-3 sm:gap-4">
          <span className={`flex min-h-11 max-w-36 min-w-14 shrink-0 items-center justify-center break-all rounded-lg px-2 font-headline text-sm font-bold ${tone.soft} text-on-surface`}>{problem.code}</span>
          <span className="min-w-0">
            <span className="block text-base font-semibold text-on-surface">{problem.name}</span>
            <span className="mt-1 block text-sm text-on-surface-variant">{problem.category || 'บริบทสังคมและสุขภาพ'}</span>
            <span className="mt-3 flex flex-wrap items-center gap-2">
              <StatusBadge label={reviewLabel} tone={reviewTone} />
              <StatusBadge label={severity === null ? 'ไม่มีน้ำหนัก taxonomy' : `น้ำหนัก taxonomy ${severity}/5`} tone="neutral" />
              <StatusBadge label={coding.label} tone="neutral" />
              <span className="text-xs font-semibold tabular-nums text-teal-700 dark:text-teal-300">คะแนน detector {confidence === null ? '—' : formatNumber(confidence)}</span>
            </span>
          </span>
        </span>
        <span className="flex shrink-0 items-center gap-2 pt-1 text-xs font-semibold text-on-surface-variant">
          <span className="hidden sm:inline">{expanded ? 'ซ่อนรายละเอียด' : 'ดูเหตุผล'}</span>
          <span aria-hidden="true" className={`material-symbols-outlined text-[20px] transition-transform ${expanded ? 'rotate-180' : ''}`}>expand_more</span>
        </span>
      </button>

      <p className="mx-4 mb-4 text-xs leading-relaxed text-on-surface-variant">{coding.note}</p>

      {problem.coding_warning && (
        <div className="mx-4 mb-4 rounded-lg bg-amber-50 p-3 text-sm leading-relaxed text-amber-950 dark:bg-amber-950/50 dark:text-amber-100">
          <p>{problem.coding_warning.message}</p>
          <a className="mt-2 inline-flex min-h-11 items-center font-semibold underline focus-visible:outline focus-visible:outline-2" href={problem.coding_warning.source_url} target="_blank" rel="noreferrer">ตรวจสอบกับ {problem.coding_warning.source}</a>
        </div>
      )}

      {expanded && (
        <div className="border-t border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-950/30 sm:p-5">
          <div className="grid gap-3 lg:grid-cols-3">
            <div className="rounded-lg bg-white p-3 dark:bg-slate-900">
              <div className="flex items-center gap-2 text-xs font-semibold text-on-surface-variant">
                <span aria-hidden="true" className="material-symbols-outlined text-[18px] text-sky-600 dark:text-sky-300">{isL2 ? 'auto_awesome' : 'rule'}</span>
                ระดับการตรวจพบ
              </div>
              <p className="mt-2 text-sm font-semibold text-on-surface">{problem.detection_level || 'ไม่ระบุระดับการตรวจพบ'}</p>
              <p className="mt-1 text-xs text-on-surface-variant">{problem.context_valid === true ? 'ระบบตรวจว่าบริบทสนับสนุนผลที่พบ' : problem.context_valid === false ? 'ควรตรวจบริบทเพิ่มเติม' : 'ยังไม่มีผลตรวจสอบบริบทที่บันทึก'}</p>
            </div>
            <div className="rounded-lg bg-white p-3 dark:bg-slate-900 lg:col-span-2">
              <div className="text-xs font-semibold text-on-surface-variant">คำและวลีที่เชื่อมโยง</div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {(problem.matched_keywords || []).length ? problem.matched_keywords.map((keyword) => (
                  <span key={`${problem.code}-${keyword}`} className="rounded-md bg-slate-100 px-2 py-1 text-xs font-medium text-on-surface dark:bg-slate-800">{keyword}</span>
                )) : <span className="text-xs text-on-surface-variant">ไม่มีคำหรือวลีที่ต้นทางบันทึกไว้สำหรับรายการนี้</span>}
              </div>
            </div>
          </div>
          <div className="mt-3 rounded-lg bg-white p-4 dark:bg-slate-900">
            <div className="text-xs font-semibold text-teal-700 dark:text-teal-300">เหตุผลที่ระบบเชื่อมโยง</div>
            <p className="mt-2 text-sm leading-relaxed text-on-surface">{problem.grounded_explanation?.summary || problem.reasoning || 'ไม่มีเหตุผลประกอบ'}</p>
            {problem.grounded_explanation?.evidence_quote && (
              <blockquote className="mt-3 border-l-2 border-teal-600 pl-3 text-sm leading-relaxed text-on-surface-variant">
                ข้อความจากเคส: “{problem.grounded_explanation.evidence_quote}”
              </blockquote>
            )}
            {(problem.evidence_aspects || []).length > 0 && (
              <div className="mt-4 border-t border-slate-200 pt-3 dark:border-slate-700">
                <div className="text-xs font-semibold text-on-surface-variant">มิติของเหตุการณ์ที่มีหลักฐานรองรับ</div>
                <div className="mt-2 divide-y divide-slate-200 dark:divide-slate-700">
                  {problem.evidence_aspects.map((aspect) => (
                    <div className="py-3 first:pt-0 last:pb-0" key={aspect.id}>
                      <div className="text-sm font-semibold text-on-surface">{aspect.label}</div>
                      <p className="mt-1 text-sm leading-relaxed text-on-surface-variant">{aspect.summary}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {problem.reasoning && problem.grounded_explanation?.summary && (
              <details className="clinical-details mt-3 text-xs text-on-surface-variant">
                <summary className="min-h-11 py-2 font-semibold text-teal-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-teal-300">ดูเหตุผลจาก detector</summary>
                <p className="pb-2 leading-relaxed">{problem.reasoning}</p>
              </details>
            )}
            <p className="mt-3 text-sm leading-relaxed text-on-surface"><strong>ข้อควรพิจารณา:</strong> {problemInterpretation(problem)}</p>
          </div>
          <div className="mt-3 rounded-lg bg-white p-4 dark:bg-slate-900">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div className="text-sm font-semibold text-on-surface">การตัดสินใจของผู้ทบทวน</div>
                <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">เลือกสถานะจากข้อมูลเคสจริง ระบบจะนำไปใช้เมื่อส่งต่อให้ผู้เชี่ยวชาญ</p>
              </div>
              {active && <StatusBadge label="กำลังเชื่อมโยงหลักฐาน" tone="live" />}
            </div>
            <div className="mt-3 grid gap-2 sm:grid-cols-3" role="group" aria-label={`สถานะการทบทวนประเด็น ${problem.code}`}>
              {FINDING_REVIEW_OPTIONS.map((option) => {
                const selected = reviewState === option.id;
                const selectedClass = option.tone === 'emerald'
                  ? 'border-emerald-600 bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-200'
                  : option.tone === 'amber'
                    ? 'border-amber-500 bg-amber-50 text-amber-900 dark:bg-amber-950/40 dark:text-amber-100'
                    : 'border-slate-500 bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-100';
                return (
                  <button
                    aria-pressed={selected}
                    className={`flex min-h-11 items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 disabled:cursor-not-allowed disabled:opacity-50 ${selected ? selectedClass : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:bg-slate-800'}`}
                    disabled={disabled}
                    key={option.id}
                    onClick={() => {
                      onFocus?.(problem.code);
                      onReviewChange?.(problem.code, option.id);
                    }}
                    type="button"
                  >
                    <span className="material-symbols-outlined text-[18px]" aria-hidden="true">{option.icon}</span>
                    {option.label}
                  </button>
                );
              })}
            </div>
            {reviewState === 'pending' && <p className="mt-2 text-xs font-medium text-amber-700 dark:text-amber-300">ยังไม่ได้ระบุสถานะรายการนี้</p>}
          </div>
        </div>
      )}
    </article>
  );
}

function FilteredProblemCard({ problem }) {
  const [expanded, setExpanded] = useState(false);
  const severity = taxonomyWeight(problem);
  const confidence = detectorScore(problem);
  const coding = codingPresentation(problem);

  return (
    <article className="overflow-hidden rounded-lg border-l-4 border-slate-400 bg-slate-50/80 shadow-sm transition-all dark:border-slate-600 dark:bg-slate-900/90">
      <button
        aria-expanded={expanded}
        className="flex min-h-[96px] w-full items-start justify-between gap-4 p-4 text-left transition-colors hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-teal-600 dark:hover:bg-slate-800/80 sm:p-5"
        onClick={() => setExpanded((value) => !value)}
        type="button"
      >
        <span className="flex min-w-0 gap-3 sm:gap-4">
          <span className="flex min-h-11 max-w-36 min-w-14 shrink-0 items-center justify-center break-all rounded-lg bg-slate-200 px-2 text-sm font-bold text-slate-700 dark:bg-slate-800 dark:text-slate-300">{problem.code}</span>
          <span className="min-w-0">
            <span className="block text-base font-semibold text-slate-800 line-through decoration-slate-400 dark:text-slate-200">{problem.name}</span>
            <span className="mt-1 block text-sm text-on-surface-variant">{problem.category || 'อนุกรมวิธานรหัสปัญหา'}</span>
            <span className="mt-3 flex flex-wrap items-center gap-2">
              <StatusBadge label="คัดออกจากผลสรุป (Filtered Out)" tone="neutral" />
              <StatusBadge label={severity === null ? 'ไม่มีน้ำหนัก taxonomy' : `น้ำหนัก taxonomy ${severity}/5`} tone="neutral" />
              <StatusBadge label={coding.label} tone="neutral" />
              <span className="text-xs font-semibold tabular-nums text-slate-500">คะแนน detector เดิม {confidence === null ? '—' : formatNumber(confidence)}</span>
            </span>
          </span>
        </span>
        <span className="flex shrink-0 items-center gap-2 pt-1 text-xs font-semibold text-teal-700 dark:text-teal-300">
          <span>{expanded ? 'ซ่อนเหตุผล' : 'ดูเหตุผลที่คัดออก'}</span>
          <span aria-hidden="true" className={`material-symbols-outlined text-[20px] transition-transform ${expanded ? 'rotate-180' : ''}`}>expand_more</span>
        </span>
      </button>

      {expanded && (
        <div className="border-t border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-950/60 sm:p-5">
          <div className="rounded-lg bg-amber-50/80 p-4 border border-amber-200/80 dark:bg-amber-950/40 dark:border-amber-900/60">
            <div className="flex items-center gap-2 text-xs font-bold text-amber-900 dark:text-amber-200">
              <span aria-hidden="true" className="material-symbols-outlined text-[19px] text-amber-600">info</span>
              เหตุผลที่ระบบคัดออก (Filter Reason)
            </div>
            <p className="mt-2 text-sm font-semibold leading-relaxed text-amber-950 dark:text-amber-100">
              {problem.reasoning || problem.grounded_explanation?.summary || 'ผลต้นทางไม่ได้ระบุเหตุผลที่คัดออกรายการนี้'}
            </p>
            {problem.grounded_explanation?.evidence_quote && (
              <blockquote className="mt-3 border-l-2 border-amber-500 pl-3 text-xs leading-relaxed text-amber-900 dark:text-amber-200">
                ข้อความที่อ้างอิง: “{problem.grounded_explanation.evidence_quote}”
              </blockquote>
            )}
          </div>

          <div className="mt-4 grid gap-3 lg:grid-cols-2">
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-900">
              <div className="text-xs font-semibold text-on-surface-variant">คำสำคัญที่พบในข้อความ</div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {(problem.matched_keywords || []).length ? (problem.matched_keywords || []).map((kw) => (
                  <span key={`${problem.code}-${kw}`} className="rounded-md bg-slate-200 px-2 py-1 text-xs font-medium text-slate-800 dark:bg-slate-800 dark:text-slate-200">{kw}</span>
                )) : <span className="text-xs text-on-surface-variant">ไม่พบคำสำคัญเดี่ยว</span>}
              </div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-900">
              <div className="text-xs font-semibold text-on-surface-variant">ระดับที่คัดออก</div>
              <p className="mt-2 text-sm font-semibold text-on-surface">{problem.detection_level || 'ไม่ระบุระดับการตรวจพบ'} (Filtered)</p>
              <p className="mt-1 text-xs text-on-surface-variant">คัดออกอัตโนมัติด้วยกฎบริบท (Context Rule) หรือผลการประเมินจาก L2</p>
            </div>
          </div>
        </div>
      )}
    </article>
  );
}

function CandidateFilterPanel({ displayResult }) {
  const trace = displayResult.candidate_trace || {};
  const candidates = trace.candidates || displayResult.candidates || [];
  const reasons = trace.filter_reasons || displayResult.filter_reasons || [];
  const candidateCount = trace.candidate_count ?? (Array.isArray(trace.candidates) || Array.isArray(displayResult.candidates) ? candidates.length : null);

  return (
    <section className="rounded-xl bg-surface-container-low p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-headline text-lg font-bold">รายละเอียดการคัดกรอง</h2>
          <p className="mt-1 text-sm text-on-surface-variant">รายการที่ระบบพิจารณา ผ่านเกณฑ์ หรือไม่นำไปใช้</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <StatusBadge label={`Candidates ${formatNumber(candidateCount, 0)}`} />
          <StatusBadge label={`Accepted ${formatNumber(trace.final_accepted, 0)}`} tone="live" />
          <StatusBadge label={`Filtered ${formatNumber(trace.filtered_out, 0)}`} tone={trace.filtered_out ? 'warning' : 'neutral'} />
        </div>
      </div>
      <div className="mt-5 grid gap-4 lg:grid-cols-4">
        <MetricTile label="L1 Candidates" value={formatNumber(trace.l1_candidates, 0)} hint="keyword + context candidates" />
        <MetricTile label="L2 Candidates" value={formatNumber(trace.l2_candidates, 0)} hint="semantic/implicit candidates" tone={trace.l2_candidates ? 'bg-green-50 dark:bg-green-950/40' : 'bg-surface-container-lowest'} />
        <MetricTile label="Final Accepted" value={formatNumber(trace.final_accepted, 0)} hint="kept after gates" tone="bg-green-50 dark:bg-green-950/40" />
        <MetricTile label="Filtered Out" value={formatNumber(trace.filtered_out, 0)} hint="detector score/context/L2" tone={trace.filtered_out ? 'bg-yellow-50 dark:bg-yellow-950/40' : 'bg-surface-container-lowest'} />
      </div>
      <div className="mt-5 overflow-x-auto rounded-lg bg-surface-container-lowest">
        <div className="min-w-[760px]">
        <div className="grid grid-cols-[90px_1fr_120px_120px_120px] gap-3 bg-surface-container-high px-4 py-3 text-xs font-semibold text-on-surface-variant">
          <span>Code</span>
          <span>Rule / Keywords</span>
          <span>คะแนน detector</span>
          <span>L2 Need</span>
          <span>Decision</span>
        </div>
        {candidates.length ? candidates.map((candidate, index) => (
          <div key={`${candidate.code}-${index}`} className={`grid grid-cols-[90px_1fr_120px_120px_120px] gap-3 px-4 py-4 text-sm ${candidate.final_decision === 'filtered' ? 'bg-yellow-50/70 dark:bg-yellow-950/30' : ''}`}>
            <span className="font-headline font-extrabold text-teal-700">{candidate.code}</span>
            <div>
              <div className="font-semibold text-on-surface">{candidate.name}</div>
              <div className="mt-1 text-xs text-on-surface-variant">{candidate.context_rule}</div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {(candidate.matched_keywords || []).slice(0, 5).map((keyword) => <span key={`${candidate.code}-${keyword}`} className="rounded bg-surface-container px-2 py-0.5 text-[10px] font-bold">{keyword}</span>)}
              </div>
            </div>
            <span className="font-bold">{formatDetectorScore(candidate.confidence)}</span>
            <span>{candidate.needs_l2 === true ? 'needs L2' : candidate.needs_l2 === false ? 'not required' : 'ไม่ระบุ'}</span>
            <span className={candidate.final_decision === 'filtered' ? 'font-bold text-yellow-700 dark:text-yellow-300' : 'font-bold text-teal-700'}>{candidate.final_decision}</span>
          </div>
        )) : <div className="px-4 py-5 text-sm text-on-surface-variant">ยังไม่มีรายละเอียดการคัดกรอง</div>}
        </div>
      </div>
      {reasons.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {reasons.map((reason) => (
            <span key={reason.reason} className="rounded bg-surface-container-high px-3 py-1 text-xs font-semibold text-on-surface-variant">{reason.reason}: {reason.count}</span>
          ))}
        </div>
      )}
    </section>
  );
}

function H2LEquationBreakdown({ displayResult }) {
  const rows = useMemo(
    () => [...(displayResult.h2l_scoring_trace || [])].sort((left, right) => {
      const leftScore = Number(left?.final_score ?? left?.breakdown?.S_final ?? Number.NEGATIVE_INFINITY);
      const rightScore = Number(right?.final_score ?? right?.breakdown?.S_final ?? Number.NEGATIVE_INFINITY);
      if (rightScore !== leftScore) return rightScore - leftScore;
      return Number(left?.rank ?? Number.MAX_SAFE_INTEGER) - Number(right?.rank ?? Number.MAX_SAFE_INTEGER);
    }),
    [displayResult.h2l_scoring_trace]
  );
  const docs = displayResult.retrieved_docs || [];
  const problems = displayResult.problems || [];
  const detectionInfo = displayResult.detection_info || {};
  const requestedStrategy = displayResult.requested_strategy || '';
  const isEnhancedStrategy = requestedStrategy.startsWith('h2l-');
  const polarityEffect = displayResult.polarity_effect || {};
  const polarityRows = polarityEffect.rows || [];
  const negationMarkers = polarityEffect.negation_markers || [];
  const polarityAdjustedRows = polarityRows.filter((row) => Number(row.gate ?? 1) < 1 || row.decision === 'filtered');
  const [selectedKey, setSelectedKey] = useState('');

  const rowKeys = rows.map((row) => `${row.rank}-${row.doc_id}`);
  const activeKey = rowKeys.includes(selectedKey) ? selectedKey : rowKeys[0];
  const selectedRow = rows.find((row) => `${row.rank}-${row.doc_id}` === activeKey) || rows[0];
  const selectedDoc = docs.find((doc) => doc.rank === selectedRow?.rank && doc.id === selectedRow?.doc_id);
  const breakdown = selectedRow?.breakdown || {};
  const sortedFactors = [...(Array.isArray(breakdown.factors) ? breakdown.factors : [])].sort((left, right) => {
    const rightWeight = Number(right?.['w·Φ'] ?? Number.NEGATIVE_INFINITY);
    const leftWeight = Number(left?.['w·Φ'] ?? Number.NEGATIVE_INFINITY);
    if (rightWeight !== leftWeight) return rightWeight - leftWeight;
    return Number(right?.['Φ_i'] ?? Number.NEGATIVE_INFINITY) - Number(left?.['Φ_i'] ?? Number.NEGATIVE_INFINITY);
  });
  const hasBreakdown = rows.length > 0 && Object.keys(breakdown).length > 0;
  const alphaEff = recordedNumber(breakdown['α_eff']);
  const meanSignal = recordedNumber(breakdown['mean(w·Φ)']);
  const boost = recordedNumber(breakdown.boost);
  const profilePrior = recordedNumber(breakdown['P(rel|profile)']);
  const caseSummaryItems = [
    {
      key: 'problem_scope',
      label: 'Problem Scope',
      value: breakdown.n_problems ?? detectionInfo.final_count ?? problems.length,
      meaning: 'จำนวน problem ที่เข้ามามีผลกับสมการของเคสนี้',
    },
    {
      key: 'alpha_base',
      label: 'alpha0',
      value: breakdown['α₀'],
      meaning: 'น้ำหนักตั้งต้นของ H2L ก่อนปรับตามเคส',
    },
    {
      key: 'alpha_adaptive',
      label: 'alpha adaptive',
      value: breakdown['α_adaptive'],
      meaning: 'น้ำหนัก H2L หลังดูจำนวนปัญหาและความเข้มของเคส',
    },
    {
      key: 'severity_entropy',
      label: 'Taxonomy Weight Entropy',
      value: breakdown.H_severity,
      meaning: 'การกระจายของน้ำหนักรหัสใน taxonomy ระหว่างประเด็นที่พบ ไม่ใช่การกระจายของระดับอาการหรือความเสี่ยงทางคลินิก',
    },
    {
      key: 'kl_penalty',
      label: 'KL Penalty',
      value: breakdown.KL_penalty,
      meaning: 'ตัวเบรกไม่ให้ prior เอียงไปทาง problem เดียวมากเกินไป',
    },
    {
      key: 'filtered',
      label: 'Filtered Candidates',
      value: detectionInfo.filtered_count,
      meaning: 'จำนวน candidate ที่ถูก context / polarity / L2 ตัดออกจากเคสนี้',
    },
    {
      key: 'polarity_gate',
      label: 'Polarity Gate',
      value: polarityAdjustedRows.length,
      meaning: negationMarkers.length
        ? `ลดน้ำหนักหรือกรอง ${polarityAdjustedRows.length} candidate จาก ${polarityRows.length} แถว โดยอิง negation เช่น ${negationMarkers.slice(0, 3).join(', ')}`
        : 'ไม่พบ negation marker ชัดเจน จึงไม่เกิดการลดน้ำหนักจาก polarity gate',
    },
  ].filter((item) => item.value !== undefined && item.value !== null);
  const topDrivers = sortedFactors.slice(0, 3);
  const visualSteps = [
    { id: 'base', label: 'คะแนนตั้งต้น', value: breakdown.S_rerank, x: 70, tone: '#14b8a6' },
    { id: 'alpha', label: 'alpha ที่ใช้จริง', value: breakdown['α_eff'], x: 250, tone: '#0ea5e9' },
    { id: 'signal', label: 'สัญญาณปัญหา', value: breakdown['mean(w·Φ)'], x: 430, tone: '#8b5cf6' },
    { id: 'boost', label: 'ตัวคูณ', value: breakdown.boost, x: 610, tone: '#10b981' },
    { id: 'final', label: 'คะแนนสุดท้าย', value: breakdown.S_final, x: 790, tone: '#ef4444' },
  ].filter((step) => step.value !== undefined && step.value !== null);
  const contributionBars = [
    {
      id: 'alpha',
      label: 'alpha / น้ำหนัก H2L',
      value: alphaEff,
      raw: breakdown['α_eff'],
      purpose: 'กำหนดว่า H2L จะเข้าไปปรับคะแนนตั้งต้นมากแค่ไหน',
      low: 'คะแนนค้นหาเดิมมีอิทธิพลมากกว่า',
      high: 'สัญญาณปัญหาใน H2L มีแรงดันคะแนนมากขึ้น',
      effect: 'ค่าที่บันทึกถูกใช้ใน exp(alpha × signal) ไม่ใช่ระดับอาการหรือเกณฑ์วินิจฉัย',
    },
    {
      id: 'signal',
      label: 'problem signal / สัญญาณปัญหา',
      value: meanSignal,
      raw: breakdown['mean(w·Φ)'],
      purpose: 'สัญญาณการเชื่อมโยงประเด็นกับเอกสารที่สมการภายในระบบคำนวณ',
      low: 'เอกสารยังเชื่อมกับปัญหานี้ไม่ชัด',
      high: 'ระบบให้สัญญาณการเชื่อมโยงประเด็นกับเอกสารมากขึ้น',
      effect: 'ต้องอ่านร่วมกับ alpha และ boost ที่บันทึก ไม่ยืนยันว่าหลักฐานถูกต้องทางคลินิก',
    },
    {
      id: 'boost',
      label: 'boost / ตัวคูณคะแนน',
      value: boost,
      raw: breakdown.boost,
      purpose: 'แปลง alpha และสัญญาณปัญหาให้เป็นตัวคูณคะแนน',
      low: 'ต่ำกว่า 1 คือกดคะแนนลง',
      high: 'มากกว่า 1 คือยกคะแนนขึ้น',
      effect: boost > 1 ? 'ตัวคูณนี้เพิ่มขนาดคะแนนตั้งต้น ก่อนคูณ profile prior' : boost < 1 ? 'ตัวคูณนี้ลดขนาดคะแนนตั้งต้น ก่อนคูณ profile prior' : 'ตัวคูณนี้เท่ากับ 1 ก่อนคูณ profile prior',
    },
    {
      id: 'profile',
      label: 'profile prior / ความเข้ากับโปรไฟล์',
      value: profilePrior,
      raw: breakdown['P(rel|profile)'],
      purpose: 'น้ำหนัก prior ของเอกสารจากโปรไฟล์ประเด็นที่ระบบตรวจพบ',
      low: 'เอกสารอาจไม่ตรงบริบทเคส จึงถ่วงคะแนนลง',
      high: 'เอกสารเข้ากับโปรไฟล์เคส จึงช่วยรักษาหรือยกคะแนน',
      effect: 'เป็นตัวคูณภายในสมการ ยังไม่ใช่ความน่าจะเป็นของ relevance ที่ผ่านการสอบเทียบ',
    },
  ].filter((item) => item.value !== null);
  const summaryTerms = [
    { key: 'S_rerank', label: 'S rerank', meaning: 'คะแนนตั้งต้นจากตัวค้นหา/ตัวจัดอันดับเอกสาร' },
    { key: 'α₀', label: 'alpha เริ่มต้น', meaning: 'น้ำหนักพื้นฐานของ H2L' },
    { key: 'α_adaptive', label: 'alpha ตามเคส', meaning: 'ปรับตามจำนวนปัญหาและความมั่นใจของเคสนี้' },
    { key: 'KL_penalty', label: 'KL penalty', meaning: 'ตัวเบรกเมื่อ prior กระจุกที่ปัญหาใดปัญหาหนึ่งมากเกินไป' },
    { key: 'α_eff', label: 'alpha ที่ใช้จริง', meaning: 'น้ำหนักสุดท้ายหลังผ่าน entropy และ KL penalty' },
    { key: 'mean(w·Φ)', label: 'สัญญาณปัญหาเฉลี่ย', meaning: 'ค่าเฉลี่ยของสัญญาณแต่ละปัญหาที่สัมพันธ์กับเอกสารนี้' },
    { key: 'boost', label: 'ตัวคูณเพิ่มคะแนน', meaning: 'ค่าที่เอาไปคูณกับคะแนนตั้งต้น' },
    { key: 'P(rel|profile)', label: 'น้ำหนัก profile prior', meaning: 'prior รวมจากประเด็นที่พบในเคสนี้ ไม่ใช่ความน่าจะเป็นทางคลินิก' },
    { key: 'S_final', label: 'คะแนนสุดท้าย', meaning: 'คะแนนหลัง H2L ปรับแล้ว' },
  ].filter((item) => breakdown[item.key] !== undefined && breakdown[item.key] !== null);

  if (!hasBreakdown) {
    return (
      <div className="mt-6 rounded-xl bg-surface-container-lowest p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-headline font-bold">H2L Document Score Breakdown</h3>
            <p className="mt-1 text-sm text-on-surface-variant">
              {isEnhancedStrategy
                ? 'ยังไม่มี breakdown จริงจาก runtime สำหรับเคสนี้'
                : 'ไม่มี H2L breakdown เพราะ strategy นี้ไม่ได้ใช้ H2L scoring'}
            </p>
          </div>
          <StatusBadge label={isEnhancedStrategy ? 'waiting for real h2l trace' : 'baseline: no h2l scoring'} tone="warning" />
        </div>
        <p className="mt-3 text-sm leading-relaxed text-on-surface-variant">
          {isEnhancedStrategy
            ? 'ระบบจะแสดงสมการส่วนนี้เมื่อ API ส่ง `h2l_scoring_trace` พร้อม `h2l_breakdown` กลับมาเท่านั้น เพื่อหลีกเลี่ยงการเติมข้อมูลจำลองเอง'
            : 'baseline จะรายงานเฉพาะ retrieval score เดิมของเอกสาร และจะไม่สร้าง H2L breakdown เพิ่ม เพื่อไม่ให้ผู้ใช้เข้าใจผิดว่า strategy นี้ผ่านสมการ H2L แล้ว'}
        </p>
      </div>
    );
  }

  return (
    <div className="mt-6 rounded-xl bg-surface-container-lowest p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-headline font-bold">H2L Document Score Breakdown</h3>
          <p className="mt-1 text-sm leading-relaxed text-on-surface-variant">
            สมการนี้คำนวณต่อ 1 เอกสาร โดยใช้คะแนนเอกสารจริงร่วมกับ problem prior, น้ำหนัก taxonomy, negation และ profile prior จากเคสที่กำลังวิเคราะห์
          </p>
        </div>
        <StatusBadge label={breakdown.method || 'h2l trace'} tone="live" />
      </div>

      <div className="mt-4 rounded-lg bg-surface-container-low p-3 text-xs leading-relaxed text-on-surface-variant">
        อ่านแบบง่าย: ส่วนนี้ไม่ใช่ relevance ของเอกสารอย่างเดียว แต่เป็น <strong className="text-on-surface">doc-level final score</strong> ที่เกิดจาก 2 ฝั่งรวมกัน คือ <strong className="text-on-surface">คะแนนเอกสารตั้งต้น</strong> และ <strong className="text-on-surface">สัญญาณจากเคสที่วิเคราะห์จริง</strong>
      </div>

      <div className="mt-4 rounded-xl bg-surface-container-low p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Case H2L Summary</div>
            <p className="mt-1 text-sm leading-relaxed text-on-surface-variant">
              บล็อกนี้สรุปตัวแปรระดับเคสที่ไปมีผลกับเอกสารทุกชิ้น ก่อนจะค่อยแตกลงมาดูรายละเอียดรายเอกสารด้านล่าง
            </p>
          </div>
          <StatusBadge label={`${problems.length} problems`} tone={problems.length ? 'live' : 'neutral'} />
        </div>
        <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {caseSummaryItems.map((item) => (
            <div className="rounded-lg bg-surface-container-lowest p-3" key={item.key}>
              <div className="flex items-start justify-between gap-3">
                <span className="text-xs font-bold text-on-surface-variant">{item.label}</span>
                <span className="font-headline text-lg font-extrabold text-teal-700 dark:text-teal-300">
                  {typeof item.value === 'number' ? formatNumber(item.value, item.key === 'problem_scope' || item.key === 'filtered' || item.key === 'polarity_gate' ? 0 : 4) : item.value}
                </span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">{item.meaning}</p>
            </div>
          ))}
        </div>
        <div className="mt-4 rounded-lg bg-surface-container-lowest p-3">
          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Detected Problems In This Case</div>
          <div className="mt-2 flex flex-wrap gap-2">
            {problems.length
              ? problems.slice(0, 8).map((problem) => (
                <span className="rounded bg-teal-50 px-2 py-1 text-xs font-bold text-teal-800 dark:bg-teal-950/40 dark:text-teal-100" key={problem.code}>
                  {problem.code} · {problem.name}
                </span>
              ))
              : <span className="text-xs text-on-surface-variant">ยังไม่มี detected problems จาก runtime</span>}
          </div>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {rows.map((row, index) => {
          const key = `${row.rank}-${row.doc_id}`;
          return (
            <button
              className={`rounded-lg px-3 py-2 text-left text-xs font-bold ${key === activeKey ? 'bg-teal-600 text-white' : 'bg-surface-container-low text-on-surface'}`}
              key={key}
              onClick={() => setSelectedKey(key)}
              type="button"
            >
              <div>#{index + 1} final {formatNumber(row.final_score ?? row.breakdown?.S_final, 4)}</div>
              <div className={`mt-1 text-[10px] ${key === activeKey ? 'text-white/80' : 'text-on-surface-variant'}`}>runtime rank {row.rank}</div>
            </button>
          );
        })}
      </div>

      <div className="mt-4 rounded-lg bg-surface-container-low p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="text-[10px] font-bold uppercase tracking-widest text-teal-700">Document Score Breakdown</div>
            <div className="mt-1 font-semibold text-on-surface">{selectedDoc?.title || `Doc ${selectedRow?.doc_id}`}</div>
            <p className="mt-1 text-xs text-on-surface-variant">{selectedDoc?.source || 'source not provided by runtime'}</p>
          </div>
          <div className="text-right text-xs text-on-surface-variant">
            <div>base <strong className="text-on-surface">{formatNumber(selectedRow?.base_score, 4)}</strong></div>
            <div>final <strong className="text-on-surface">{formatNumber(selectedRow?.final_score, 4)}</strong></div>
          </div>
        </div>
        <div className="mt-4 rounded bg-surface-container-lowest p-3 text-sm leading-relaxed text-on-surface">
          คะแนนสุดท้าย = คะแนนตั้งต้น × ตัวคูณจากประเด็นที่พบ × น้ำหนัก profile prior
        </div>
        <div className="mt-2 rounded bg-surface-container-lowest p-3 text-xs leading-relaxed text-on-surface-variant">
          <span className="font-bold text-on-surface">สูตรจริง:</span> S_final = S_rerank × exp(α_eff × mean(w·Φ)) × P(rel|profile)
        </div>
        {!!topDrivers.length && (
          <div className="mt-3 rounded bg-surface-container-lowest p-3 text-xs leading-relaxed text-on-surface-variant">
            <span className="font-bold text-on-surface">ตัวดันคะแนนหลักของเอกสารนี้:</span>{' '}
            {topDrivers.map((factor) => `${factor.code} (${formatNumber(factor['w·Φ'], 4)})`).join(' · ')}
          </div>
        )}
      </div>

      <div className="mt-4 overflow-hidden rounded-xl bg-surface-container-low p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Realtime score path</div>
            <p className="mt-1 text-sm text-on-surface-variant">เส้นนี้ใช้ค่าจริงของเอกสารที่เลือก แสดงลำดับการปรับคะแนนจากซ้ายไปขวา</p>
          </div>
          <StatusBadge label={selectedRow?.semantic_used ? 'semantic used' : 'keyword/fallback'} tone={selectedRow?.semantic_used ? 'live' : 'neutral'} />
        </div>
        <svg className="h-[230px] w-full select-none" viewBox="0 0 880 230">
          <defs>
            <marker id="h2l-score-arrow" markerHeight="7" markerWidth="7" orient="auto" refX="6" refY="3.5">
              <polygon fill="#14b8a6" points="0 0, 7 3.5, 0 7" />
            </marker>
          </defs>
          <path className="h2l-equation-edge" d="M 70 112 C 160 112, 160 112, 250 112 S 340 112, 430 112 S 520 112, 610 112 S 700 112, 790 112" fill="none" markerEnd="url(#h2l-score-arrow)" stroke="#14b8a6" strokeOpacity="0.45" strokeWidth="3" />
          <circle className="h2l-score-packet" fill="#14b8a6" r="6">
            <animateMotion dur="2.8s" path="M 70 112 C 160 112, 160 112, 250 112 S 340 112, 430 112 S 520 112, 610 112 S 700 112, 790 112" repeatCount="indefinite" />
          </circle>
          {visualSteps.map((step) => (
            <g key={step.id}>
              <rect fill="#f8fafc" height="86" rx="8" stroke={step.tone} strokeOpacity="0.55" strokeWidth="1.6" width="142" x={step.x - 71} y="69" />
              <rect fill={step.tone} height="5" opacity="0.9" rx="2.5" width="92" x={step.x - 46} y="142" />
              <text fill="#0f172a" fontSize="12" fontWeight="800" textAnchor="middle" x={step.x} y="94">{step.label}</text>
              <text fill={step.tone} fontSize="19" fontWeight="900" textAnchor="middle" x={step.x} y="122">{formatNumber(step.value, 4)}</text>
            </g>
          ))}
          <text fill="#64748b" fontSize="12" fontWeight="700" x="245" y="40">exp(alpha × signal)</text>
          <text fill="#64748b" fontSize="12" fontWeight="700" x="598" y="40">× profile prior</text>
        </svg>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          {contributionBars.map((item) => (
            <div key={item.id} className="rounded-lg bg-surface-container-lowest p-3">
              <div className="flex items-center justify-between gap-2 text-xs">
                <span className="font-bold text-on-surface">{item.label}</span>
                <span className="font-bold text-teal-700 dark:text-teal-300">{formatNumber(item.raw, 4)}</span>
              </div>
              <p className="mt-3 text-xs leading-relaxed text-on-surface">{item.purpose}</p>
              <div className="mt-3 space-y-2 text-[11px] leading-relaxed text-on-surface-variant">
                <p><span className="font-bold text-on-surface">ค่าน้อย:</span> {item.low}</p>
                <p><span className="font-bold text-on-surface">ค่ามาก:</span> {item.high}</p>
                <p className="rounded-md bg-surface-container-low px-2 py-1.5"><span className="font-bold text-on-surface">ผลตอนนี้:</span> {item.effect}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {summaryTerms.map((term) => (
          <div key={term.key} className="rounded-lg bg-surface-container-low p-3">
            <div className="flex items-start justify-between gap-3">
              <span className="text-xs font-bold text-on-surface-variant">{term.label}</span>
              <span className="font-headline text-lg font-extrabold text-teal-700">{formatNumber(breakdown[term.key], 4)}</span>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">{term.meaning}</p>
          </div>
        ))}
      </div>

      {sortedFactors.length > 0 && (
        <div className="mt-5 overflow-x-auto rounded-lg bg-surface-container-low">
          <div className="min-w-[900px]">
            <div className="grid grid-cols-[90px_90px_90px_90px_90px_90px_90px_90px_1fr] gap-2 bg-surface-container-high px-3 py-3 text-[10px] font-bold uppercase text-on-surface-variant">
              <span>Code</span>
              <span>C(p|q)</span>
              <span>P(d|p)</span>
              <span>P(p)</span>
              <span>IDF</span>
              <span>G neg</span>
              <span>Φ</span>
              <span>w·Φ</span>
              <span>วิธีจับคู่</span>
            </div>
            {sortedFactors.map((factor) => (
              <div key={`${activeKey}-${factor.code}`} className="grid grid-cols-[90px_90px_90px_90px_90px_90px_90px_90px_1fr] gap-2 border-t border-outline-variant/15 px-3 py-3 text-xs text-on-surface">
                <span className="font-headline font-extrabold text-teal-700">{factor.code}</span>
                <span>{formatNumber(factor['C(p|q)'], 4)}</span>
                <span>{formatNumber(factor['P(d|p)'], 4)}</span>
                <span>{formatNumber(factor['P(p)'], 4)}</span>
                <span>{formatNumber(factor.IDF, 4)}</span>
                <span>{formatNumber(factor.G_neg, 4)}</span>
                <span>{formatNumber(factor['Φ_i'], 4)}</span>
                <span>{formatNumber(factor['w·Φ'], 4)}</span>
                <span className="text-on-surface-variant">{factor.match_method || 'runtime did not provide method'}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="mt-4 grid gap-3 text-xs leading-relaxed text-on-surface-variant md:grid-cols-2">
        <p><strong className="text-on-surface">alpha</strong> คือระดับที่ระบบให้ความสำคัญกับปัญหาที่ตรวจพบในเคสนี้</p>
        <p><strong className="text-on-surface">KL penalty</strong> คือเบรกกันคะแนนพุ่ง เมื่อ prior เอียงไปที่ปัญหาเดียวมากเกินไป</p>
        <p><strong className="text-on-surface">Φ</strong> คือสัญญาณรวมของปัญหาหนึ่ง เช่น ความมั่นใจ ความใกล้กับเอกสาร prior IDF และ negation gate</p>
        <p><strong className="text-on-surface">boost</strong> คือตัวคูณที่ H2L ใช้เพิ่มหรือลดคะแนนเอกสารจากคะแนนตั้งต้น</p>
      </div>
    </div>
  );
}

function EvidenceSection({ activeFindingCode, displayResult, onClearFinding }) {
  const docs = displayResult.retrieved_docs || [];
  const trace = displayResult.retrieval_trace || {};
  const docScaling = displayResult.doc_scaling || {};
  const selectedTopK = displayResult.top_k || docScaling.selected_top_k || trace.docs_requested || docs.length;
  const hasErrors = (trace.errors || []).length > 0;
  const topDocs = docs.slice(0, 3);
  const extraDocs = docs.slice(3);
  const getEvidenceCodes = (doc) => (doc.matched_problem_evidence || [])
    .map((item) => (typeof item === 'string' ? item : item?.code))
    .filter(Boolean);
  const linkedDocumentCount = activeFindingCode
    ? docs.filter((doc) => getEvidenceCodes(doc).includes(activeFindingCode)).length
    : 0;
  const cleanMarkdownString = (str) => {
    if (!str) return '';
    return str
      .replace(/\|/g, ' ')
      .replace(/-{3,}/g, '')
      .replace(/\s+/g, ' ')
      .trim();
  };

  const formatSnippet = (text) => {
    if (!text) return null;
    if (text.includes('|')) {
      const parts = text.split('|').map(p => p.trim()).filter(p => p && p !== '---' && !/^[\-\s]+$/.test(p));
      const grouped = [];
      let temp = [];
      for (let p of parts) {
        if (/^\d{3,4}$/.test(p) || /^[๐-๙]{3,4}$/.test(p)) {
          if (temp.length > 0) grouped.push(temp.join(' '));
          temp = [p];
        } else if (/^\d+$/.test(p) || /^[๐-๙]+$/.test(p)) {
          if (temp.length > 0) temp.push(`(หน้า ${p})`);
        } else {
          temp.push(p);
        }
      }
      if (temp.length > 0) grouped.push(temp.join(' '));

      if (grouped.length > 0) {
        return (
          <div className="mt-2 space-y-1.5 text-sm leading-relaxed text-on-surface">
            <div className="text-xs font-semibold text-teal-700 dark:text-teal-300">ข้อความและเนื้อหาหลักฐาน:</div>
            <ul className="list-inside list-disc space-y-1">
              {grouped.map((item, idx) => (
                <li key={idx} className="rounded-md bg-slate-50 p-2 font-medium text-on-surface dark:bg-slate-800/60">
                  {item}
                </li>
              ))}
            </ul>
          </div>
        );
      }
    }
    return <p className="mt-2 text-sm leading-relaxed text-on-surface">{cleanMarkdownString(text)}</p>;
  };

  const renderDocCard = (doc) => {
    const evidenceCodes = getEvidenceCodes(doc);
    const linkedToActiveFinding = activeFindingCode && evidenceCodes.includes(activeFindingCode);
    const cleanTitle = cleanMarkdownString(doc.title);
    const cleanSnippetSummary = cleanMarkdownString(doc.snippet);
    const docSource = doc.source || doc.metadata?.source || doc.metadata?.source_document || 'เอกสารแนวทางปฏิบัติ';
    const docChunk = doc.chunk_index ?? doc.metadata?.chunk_index;
    const docPage = doc.page_number ?? doc.page ?? doc.metadata?.page ?? doc.metadata?.page_number;
    const docSourceDoc = doc.source_document || doc.metadata?.source_document;

    return (
    <details key={`${doc.rank}-${doc.id}`} className={`clinical-details group rounded-lg bg-surface-container-lowest transition-shadow ${linkedToActiveFinding ? 'ring-2 ring-teal-500 ring-offset-2 ring-offset-surface-container-low' : ''}`}>
      <summary className="flex min-h-[112px] items-start justify-between gap-3 p-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-teal-600">
        <span className="flex min-w-0 gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-teal-50 text-sm font-bold text-teal-700 dark:bg-teal-950/50 dark:text-teal-200">{doc.rank}</span>
          <span className="min-w-0">
            <span className="block line-clamp-2 font-semibold text-on-surface">{cleanTitle}</span>
            <span className="mt-1 flex flex-wrap items-center gap-1.5 text-xs text-on-surface-variant">
              <span className="inline-flex items-center gap-1 font-medium text-slate-700 dark:text-slate-300">
                <span className="material-symbols-outlined text-[14px] text-teal-600">description</span>
                <span className="truncate max-w-[200px]" title={docSource}>{docSource}</span>
              </span>
              {(docChunk !== undefined && docChunk !== null) && (
                <span className="rounded bg-teal-50/80 px-1.5 py-0.5 text-[11px] font-semibold text-teal-800 dark:bg-teal-950/60 dark:text-teal-200">
                  ช่วงที่ {docChunk}
                </span>
              )}
              {docPage && (
                <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[11px] font-semibold text-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
                  หน้า {docPage}
                </span>
              )}
            </span>
            <span className="mt-2 block line-clamp-2 text-sm leading-relaxed text-on-surface-variant">{cleanSnippetSummary}</span>
          </span>
        </span>
        <span className="flex shrink-0 items-center gap-2">
          <StatusBadge label={`คะแนน ${formatNumber(doc.h2l_final_score ?? doc.score, 2)}`} tone="live" />
          <span aria-hidden="true" className="details-chevron material-symbols-outlined text-[20px] text-on-surface-variant transition-transform">expand_more</span>
        </span>
      </summary>
      <div className="border-t border-slate-200 p-4 dark:border-slate-800">
        <div className="mb-3 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-on-surface dark:bg-slate-800/60">
          <div className="font-semibold text-teal-800 dark:text-teal-200">ข้อมูลตำแหน่งและแหล่งอ้างอิงเอกสาร:</div>
          <div className="mt-1.5 grid gap-1 sm:grid-cols-2">
            <div><span className="text-on-surface-variant">เอกสารต้นทาง:</span> <strong>{docSource}</strong> {docSourceDoc && docSourceDoc !== docSource ? <span className="text-[11px] text-on-surface-variant">({docSourceDoc})</span> : null}</div>
            <div>
              <span className="text-on-surface-variant">ตำแหน่งอ้างอิง:</span>{' '}
              <strong>
                {docPage ? `หน้า ${docPage}` : ''}
                {docPage && docChunk !== undefined && docChunk !== null ? ' · ' : ''}
                {docChunk !== undefined && docChunk !== null ? `ช่วงเอกสารที่ ${docChunk}` : ''}
                {doc.id ? ` (Chunk ID: ${doc.id})` : ''}
              </strong>
            </div>
          </div>
        </div>
        {formatSnippet(doc.snippet)}
        <div className="mt-4 grid grid-cols-3 gap-2 text-xs tabular-nums text-on-surface-variant">
          <span className="rounded-md bg-slate-50 p-2 dark:bg-slate-800">Base <strong className="block text-on-surface">{formatNumber(doc.base_score, 3)}</strong></span>
          <span className="rounded-md bg-slate-50 p-2 dark:bg-slate-800">Rerank <strong className="block text-on-surface">{formatNumber(doc.rerank_score, 3)}</strong></span>
          <span className="rounded-md bg-slate-50 p-2 dark:bg-slate-800">H2L <strong className="block text-on-surface">{formatNumber(doc.h2l_final_score, 3)}</strong></span>
        </div>
        <div className="mt-3 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-on-surface dark:bg-slate-800/70">
          {doc.reason}
          {(doc.matched_problem_evidence || []).length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {evidenceCodes.map((code) => <span key={`${doc.id}-${code}`} className={`rounded-md px-2 py-1 font-semibold ${code === activeFindingCode ? 'bg-teal-600 text-white' : 'bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-200'}`}>{code}</span>)}
            </div>
          )}
        </div>
      </div>
    </details>
    );
  };

  const extraDocSources = Array.from(new Set(extraDocs.map(d => d.source || d.metadata?.source || d.metadata?.source_document).filter(Boolean)));
  const extraDocChunks = extraDocs.map(d => Number(d.chunk_index ?? d.metadata?.chunk_index)).filter(v => !isNaN(v));
  const minChunk = extraDocChunks.length ? Math.min(...extraDocChunks) : null;
  const maxChunk = extraDocChunks.length ? Math.max(...extraDocChunks) : null;
  const chunkRangeText = minChunk !== null && maxChunk !== null ? (minChunk === maxChunk ? `ช่วงที่ ${minChunk}` : `ช่วงที่ ${minChunk}-${maxChunk}`) : '';

  return (
    <section className="rounded-xl bg-surface-container-low p-6" id="evidence-section">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-headline text-lg font-bold">หลักฐานและแนวทางที่เกี่ยวข้อง</h2>
          <p className="mt-1 text-sm text-on-surface-variant">เปิดแต่ละรายการเพื่อดูข้อความ แหล่งที่มา และเหตุผลเชื่อมโยง</p>
        </div>
        <div className="flex gap-2">
          <StatusBadge label={`Top ${selectedTopK}`} tone={docs.length ? 'live' : 'neutral'} />
          <StatusBadge label={`Returned ${docs.length}`} tone={docs.length ? 'live' : 'neutral'} />
          <StatusBadge label={trace.strategy || displayResult.requested_strategy || 'strategy'} />
        </div>
      </div>
      {activeFindingCode && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-lg bg-teal-50 p-3 text-sm text-teal-950 dark:bg-teal-950/40 dark:text-teal-100" role="status">
          <span className="flex min-w-0 items-center gap-2">
            <span className="material-symbols-outlined text-[19px]" aria-hidden="true">link</span>
            <span>กำลังไฮไลต์หลักฐานของ <strong>{activeFindingCode}</strong> · เชื่อมโยง {linkedDocumentCount} รายการ</span>
          </span>
          <button className="min-h-11 rounded-lg px-3 py-2 font-semibold text-teal-800 transition-colors hover:bg-teal-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-teal-100 dark:hover:bg-teal-900/60" onClick={onClearFinding} type="button">ล้างการไฮไลต์</button>
        </div>
      )}
      {hasErrors && (
        <div className="mb-4 rounded-lg bg-error-container p-3 text-sm text-on-error-container">
          Retrieval error: {(trace.errors || []).join('; ')}
        </div>
      )}
      <div className="grid gap-3 xl:grid-cols-3">
        {!docs.length && !hasErrors && (
          <div className="rounded-xl bg-surface-container-lowest p-4 text-sm text-on-surface-variant">
            ยังไม่มี retrieved documents จาก runtime สำหรับเคสนี้
          </div>
        )}
        {topDocs.map(renderDocCard)}
      </div>
      {extraDocs.length > 0 && (
        <details className="mt-4 rounded-xl bg-surface-container-lowest p-4">
          <summary className="flex min-h-11 flex-wrap items-center justify-between gap-3 text-sm font-semibold text-teal-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-teal-300">
            <div className="flex flex-wrap items-center gap-2">
              <span>แสดงหลักฐานเพิ่มเติมอีก {extraDocs.length} รายการ</span>
              {extraDocSources.length > 0 && (
                <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-normal text-teal-800 dark:bg-teal-950/60 dark:text-teal-200">
                  แหล่งที่มา: {extraDocSources.join(', ')} {chunkRangeText ? `(${chunkRangeText})` : ''}
                </span>
              )}
            </div>
            <span aria-hidden="true" className="details-chevron material-symbols-outlined transition-transform">expand_more</span>
          </summary>
          <div className="mt-4 grid gap-3 xl:grid-cols-3">
            {extraDocs.map(renderDocCard)}
          </div>
        </details>
      )}
      <details className="clinical-details mt-4 rounded-lg bg-surface-container-lowest p-4">
        <summary className="flex min-h-11 items-center justify-between gap-3 text-sm font-semibold text-on-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">
          <span>รายละเอียดคะแนน H2L ของเอกสาร</span>
          <span aria-hidden="true" className="details-chevron material-symbols-outlined transition-transform">expand_more</span>
        </summary>
        <H2LEquationBreakdown displayResult={displayResult} />
      </details>
    </section>
  );
}

function SocialWorkCarePlanSection({ carePlan }) {
  const [copiedHis, setCopiedHis] = useState(false);
  const [activePlanTab, setActivePlanTab] = useState('intervention'); // 'intervention' | 'mdt' | 'legal' | 'his'

  if (!carePlan) return null;

  const shortTerm = carePlan.short_term_plan || {};
  const longTerm = carePlan.long_term_plan || {};
  const mdtPlan = carePlan.mdt_referral_plan || {};
  const toolsMatrix = carePlan.standardized_tools_matrix || {};
  const discharge = carePlan.discharge_planning || {};
  const legal = carePlan.legal_and_policy_frameworks || [];
  const hisJson = carePlan.his_json_export || {};
  const diagnosis = carePlan.social_diagnosis_and_risk || {};

  const handleCopyHis = () => {
    navigator.clipboard.writeText(JSON.stringify(hisJson, null, 2));
    setCopiedHis(true);
    setTimeout(() => setCopiedHis(false), 2500);
  };

  return (
    <section className="rounded-lg bg-surface-container-low p-5 sm:p-6" id="care-plan-section">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="text-xs font-semibold text-teal-700 dark:text-teal-300">Social Work Care Plan & MDT Protocol</div>
          <h2 className="mt-1 font-headline text-xl font-bold text-on-surface">แผนการช่วยเหลือทางสังคมสงเคราะห์และสหวิชาชีพ</h2>
          <p className="mt-1 text-sm text-on-surface-variant">ร่างข้อเสนอจากกฎของระบบและประเด็นที่ตรวจพบ ผู้ปฏิบัติงานต้องตรวจสอบบริบท ความต้องการ และความเห็นของผู้รับบริการก่อนใช้</p>
        </div>
        <StatusBadge label="ยังไม่มีผลประเมินความเสี่ยงทางคลินิก" tone="neutral" />
      </div>

      {(diagnosis.safety_alerts || []).map((alert) => (
        <div className="mt-4 rounded-lg bg-amber-50 p-4 text-sm leading-relaxed text-amber-950 dark:bg-amber-950/50 dark:text-amber-100" key={`${alert.status}-${(alert.source_codes || []).join('-')}`}>
          <p className="font-semibold">ประเด็นความปลอดภัยที่ต้องทบทวน</p>
          <p className="mt-1">{alert.message}</p>
          <p className="mt-2 text-xs">รหัสที่ระบบตรวจพบ: {(alert.source_codes || []).join(', ') || 'ไม่ระบุ'}</p>
        </div>
      ))}

      <div className="mt-5 grid grid-cols-2 gap-2 rounded-lg bg-slate-100 p-1 dark:bg-slate-800 sm:grid-cols-4" role="group" aria-label="มุมมองร่างแผนช่วยเหลือ">
        <button
          aria-pressed={activePlanTab === 'intervention'}
          className={`flex min-h-11 items-center justify-center gap-2 rounded-md px-3 py-2 text-xs sm:text-sm font-semibold transition-colors ${activePlanTab === 'intervention' ? 'bg-white text-teal-800 shadow-sm dark:bg-slate-700 dark:text-teal-200' : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white'}`}
          onClick={() => setActivePlanTab('intervention')}
          type="button"
        >
          <span aria-hidden="true" className="material-symbols-outlined text-[19px]">event_note</span>
          แผนช่วยเหลือ 0-1 ปี
        </button>
        <button
          aria-pressed={activePlanTab === 'mdt'}
          className={`flex min-h-11 items-center justify-center gap-2 rounded-md px-3 py-2 text-xs sm:text-sm font-semibold transition-colors ${activePlanTab === 'mdt' ? 'bg-white text-teal-800 shadow-sm dark:bg-slate-700 dark:text-teal-200' : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white'}`}
          onClick={() => setActivePlanTab('mdt')}
          type="button"
        >
          <span aria-hidden="true" className="material-symbols-outlined text-[19px]">group</span>
          เครื่องมือ & สหวิชาชีพ
        </button>
        <button
          aria-pressed={activePlanTab === 'legal'}
          className={`flex min-h-11 items-center justify-center gap-2 rounded-md px-3 py-2 text-xs sm:text-sm font-semibold transition-colors ${activePlanTab === 'legal' ? 'bg-white text-teal-800 shadow-sm dark:bg-slate-700 dark:text-teal-200' : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white'}`}
          onClick={() => setActivePlanTab('legal')}
          type="button"
        >
          <span aria-hidden="true" className="material-symbols-outlined text-[19px]">gavel</span>
          ข้อกฎหมาย & ระเบียบ
        </button>
        <button
          aria-pressed={activePlanTab === 'his'}
          className={`flex min-h-11 items-center justify-center gap-2 rounded-md px-3 py-2 text-xs sm:text-sm font-semibold transition-colors ${activePlanTab === 'his' ? 'bg-white text-teal-800 shadow-sm dark:bg-slate-700 dark:text-teal-200' : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white'}`}
          onClick={() => setActivePlanTab('his')}
          type="button"
        >
          <span aria-hidden="true" className="material-symbols-outlined text-[19px]">database</span>
          HIS JSON Export
        </button>
      </div>

      <div className="mt-5">
        {/* Tab 1: Intervention Plan (Short-term & Long-term) */}
        {activePlanTab === 'intervention' && (
          <div className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              {/* Short-term */}
              <div className="rounded-lg border border-teal-200 bg-teal-50/50 p-4 dark:border-teal-900 dark:bg-teal-950/30">
                <div className="flex items-center gap-2 font-bold text-teal-950 dark:text-teal-100">
                  <span aria-hidden="true" className="material-symbols-outlined text-teal-700 dark:text-teal-300">alarm</span>
                  <span>แผนการช่วยเหลือระยะสั้น (0 - 3 เดือน)</span>
                </div>
                <div className="mt-2 text-xs font-semibold text-teal-800 dark:text-teal-200">{shortTerm.timeframe}</div>
                
                <div className="mt-3">
                  <div className="text-xs font-bold uppercase tracking-wider text-teal-900 dark:text-teal-200">วัตถุประสงค์เฉพาะหน้า:</div>
                  <ul className="mt-1 list-disc space-y-1 pl-4 text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                    {(shortTerm.objectives || []).map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div className="mt-3">
                  <div className="text-xs font-bold uppercase tracking-wider text-teal-900 dark:text-teal-200">การดำเนินการทันที (Action Items):</div>
                  <ul className="mt-1 space-y-1 text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                    {(shortTerm.action_items || []).map((item, idx) => (
                      <li key={idx} className="flex items-start gap-1.5">
                        <span aria-hidden="true" className="material-symbols-outlined text-[15px] text-teal-700 dark:text-teal-300">check_circle</span>
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-3 border-t border-teal-200 pt-3 dark:border-teal-900">
                  <div className="text-xs font-bold text-teal-900 dark:text-teal-200">ภาคีเครือข่ายส่งต่อทันที:</div>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {(shortTerm.referral_networks || []).map((ref, idx) => (
                      <span key={idx} className="rounded-md bg-white px-2 py-1 text-xs font-medium text-teal-900 shadow-sm dark:bg-slate-900 dark:text-teal-200">
                        {ref}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Long-term */}
              <div className="rounded-lg border border-indigo-200 bg-indigo-50/50 p-4 dark:border-indigo-900 dark:bg-indigo-950/30">
                <div className="flex items-center gap-2 font-bold text-indigo-950 dark:text-indigo-100">
                  <span aria-hidden="true" className="material-symbols-outlined text-indigo-700 dark:text-indigo-300">psychology</span>
                  <span>แผนการช่วยเหลือระยะยาว (6 เดือน - 1 ปีขึ้นไป)</span>
                </div>
                <div className="mt-2 text-xs font-semibold text-indigo-800 dark:text-indigo-200">{longTerm.timeframe}</div>

                <div className="mt-3">
                  <div className="text-xs font-bold uppercase tracking-wider text-indigo-900 dark:text-indigo-200">วัตถุประสงค์ระยะยาว:</div>
                  <ul className="mt-1 list-disc space-y-1 pl-4 text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                    {(longTerm.objectives || []).map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>

                <div className="mt-3">
                  <div className="text-xs font-bold uppercase tracking-wider text-indigo-900 dark:text-indigo-200">กิจกรรมพัฒนา & เสริมพลัง (Empowerment):</div>
                  <ul className="mt-1 space-y-1 text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                    {(longTerm.empowerment_actions || []).map((item, idx) => (
                      <li key={idx} className="flex items-start gap-1.5">
                        <span aria-hidden="true" className="material-symbols-outlined text-[15px] text-indigo-700 dark:text-indigo-300">verified</span>
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-3 border-t border-indigo-200 pt-3 dark:border-indigo-900">
                  <div className="text-xs font-bold text-indigo-900 dark:text-indigo-200">เกณฑ์การยุติเคส (Discharge Criteria):</div>
                  <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                    {(longTerm.discharge_criteria || []).map((crit, idx) => (
                      <li key={idx}>{crit}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Standardized Tools & MDT */}
        {activePlanTab === 'mdt' && (
          <div className="space-y-4">
            <div className="rounded-lg bg-white p-4 shadow-sm dark:bg-slate-900">
              <h3 className="text-sm font-bold text-on-surface">เครื่องมือที่ควรพิจารณาประเมิน</h3>
              <p className="mt-2 text-sm text-on-surface-variant">ยังไม่มีคำตอบรายข้อ คะแนนรวม หรือผู้ประเมิน จึงยังแปลผลมาตราวัดไม่ได้ การตรวจพบข้อความไม่ทดแทนการทำแบบประเมิน</p>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <div className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-xs text-on-surface">{toolsMatrix.functional_status_adl?.tool || 'Barthel ADL Index'}</span>
                    <StatusBadge label="เครื่องมือที่เสนอให้พิจารณา" tone="neutral" />
                  </div>
                  <p className="mt-1 text-xs text-on-surface-variant">ยังไม่มีคะแนน Barthel ADL ที่บันทึก จึงยังไม่แสดงระดับความสามารถ</p>
                </div>

                <div className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-xs text-on-surface">{toolsMatrix.caregiver_burden?.tool || 'Caregiver Strain Index (CSI)'}</span>
                    <StatusBadge label="เครื่องมือที่เสนอให้พิจารณา" tone="neutral" />
                  </div>
                  <p className="mt-1 text-xs text-on-surface-variant">ยังไม่มีคะแนนภาระผู้ดูแลที่บันทึก จึงยังไม่แสดงระดับภาระ</p>
                </div>

                <div className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-xs text-on-surface">{toolsMatrix.psychosocial_screening?.tool || '2Q / 9Q / 8Q / ST-5'}</span>
                    <StatusBadge label="เครื่องมือที่เสนอให้พิจารณา" tone="neutral" />
                  </div>
                  <p className="mt-1 text-xs text-on-surface-variant">ยังไม่มีคำตอบและคะแนน 8Q ที่บันทึก จึงยังไม่แปลผลความเสี่ยงจากแบบวัด</p>
                </div>

                <div className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-xs text-on-surface">{toolsMatrix.family_network?.tool || 'Genogram & Eco-Map'}</span>
                    <StatusBadge label="เครื่องมือที่เสนอให้พิจารณา" tone="neutral" />
                  </div>
                  <p className="mt-1 text-xs text-on-surface-variant">{toolsMatrix.family_network?.description}</p>
                </div>
              </div>
            </div>

            <div className="rounded-lg bg-white p-4 shadow-sm dark:bg-slate-900">
              <h3 className="text-sm font-bold text-on-surface">การบูรณาการทีมสหวิชาชีพ (Multidisciplinary Team Integration)</h3>
              <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                <div className="rounded-md bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="flex items-center gap-1.5 font-bold text-xs text-teal-800 dark:text-teal-300">
                    <span aria-hidden="true" className="material-symbols-outlined text-[17px]">stethoscope</span>
                    แพทย์ & พยาบาล (Physicians/Nurses)
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700 dark:text-slate-300">{mdtPlan.physician_nursing}</p>
                </div>

                <div className="rounded-md bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="flex items-center gap-1.5 font-bold text-xs text-indigo-800 dark:text-indigo-300">
                    <span aria-hidden="true" className="material-symbols-outlined text-[17px]">accessibility_new</span>
                    กายภาพ & กิจกรรมบำบัด (PT/OT)
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700 dark:text-slate-300">{mdtPlan.rehabilitation_pt_ot}</p>
                </div>

                <div className="rounded-md bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="flex items-center gap-1.5 font-bold text-xs text-amber-800 dark:text-amber-300">
                    <span aria-hidden="true" className="material-symbols-outlined text-[17px]">psychology_alt</span>
                    จิตแพทย์ & นักจิตวิทยา
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700 dark:text-slate-300">{mdtPlan.mental_health}</p>
                </div>

                <div className="rounded-md bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="flex items-center gap-1.5 font-bold text-xs text-rose-800 dark:text-rose-300">
                    <span aria-hidden="true" className="material-symbols-outlined text-[17px]">medication</span>
                    เภสัชกร & นักโภชนาการ
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700 dark:text-slate-300">{mdtPlan.pharmacist_dietitian}</p>
                </div>

                <div className="rounded-md bg-slate-50 p-3 dark:bg-slate-800 sm:col-span-2 lg:col-span-2">
                  <div className="flex items-center gap-1.5 font-bold text-xs text-emerald-800 dark:text-emerald-300">
                    <span aria-hidden="true" className="material-symbols-outlined text-[17px]">share_location</span>
                    เครือข่ายชุมชน & พมจ. (Community Network)
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700 dark:text-slate-300">{mdtPlan.community_network}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Tab 3: Legal & Policy Frameworks */}
        {activePlanTab === 'legal' && (
          <div className="rounded-lg bg-white p-4 shadow-sm dark:bg-slate-900">
            <h3 className="text-sm font-bold text-on-surface">กรอบกฎหมาย สิทธิประโยชน์ และระเบียบที่เกี่ยวข้องกับเคสนี้</h3>
            <div className="mt-3 space-y-2">
              {legal.map((item, idx) => (
                <div key={idx} className="flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-800/70">
                  <span aria-hidden="true" className="material-symbols-outlined text-teal-700 dark:text-teal-300">gavel</span>
                  <span className="font-semibold text-slate-800 dark:text-slate-200">{item}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 4: HIS JSON Export */}
        {activePlanTab === 'his' && (
          <div className="rounded-lg bg-slate-900 p-4 text-white">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-sm font-bold text-teal-300">JSON สำหรับเตรียมข้อมูลส่งต่อ HIS / EHR</h3>
                <p className="mt-0.5 text-xs text-slate-400">โครงสร้างส่งออกของโครงการ ต้องตรวจสอบการจับคู่ข้อมูลและมาตรฐานของระบบปลายทางก่อนนำเข้า</p>
              </div>
              <button
                className="flex items-center gap-1.5 rounded-md bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-teal-500"
                onClick={handleCopyHis}
                type="button"
              >
                <span aria-hidden="true" className="material-symbols-outlined text-[16px]">{copiedHis ? 'check' : 'content_copy'}</span>
                {copiedHis ? 'คัดลอกสำเร็จแล้ว!' : 'คัดลอก JSON'}
              </button>
            </div>
            <pre className="mt-3 max-h-72 overflow-x-auto rounded-md bg-slate-950 p-3 font-mono text-xs text-emerald-400">
              {JSON.stringify(hisJson, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </section>
  );
}

function AnalysisTab({
  displayResult,
  findingReviewStates,
  onFindingReviewChange,
  reviewDisabled,
  onRunPairedComparison,
  comparisonLoading = false,
}) {
  const problems = displayResult.problems || [];
  const metrics = displayResult.metrics || {};
  const recordedWeights = problems.map(taxonomyWeight).filter((value) => value !== null);
  const maxSeverity = taxonomyWeight({ severity: metrics.max_severity }) ?? (recordedWeights.length ? Math.max(...recordedWeights) : null);
  const highSeverityCount = problems.filter((problem) => taxonomyWeight(problem) >= 4).length;
  const reviewCount = Number(displayResult.detection_info?.ambiguity_summary?.review_count ?? problems.filter((problem) => problem.review_status !== 'confirmed').length);
  const priorityRank = { mandatory: 0, critical: 0, high: 1, medium: 2, moderate: 2, low: 3 };
  const tools = [...(displayResult.tools || [])].sort((left, right) => {
    const leftRank = priorityRank[String(left.priority || '').toLowerCase()] ?? 4;
    const rightRank = priorityRank[String(right.priority || '').toLowerCase()] ?? 4;
    return leftRank - rightRank || String(left.name || '').localeCompare(String(right.name || ''), 'th');
  });
  const topTools = tools.slice(0, 3);
  const extraTools = tools.slice(3);
  const [focusedFindingCode, setFocusedFindingCode] = useState('');
  const activeFindingCode = problems.some((problem) => problem.code === focusedFindingCode) ? focusedFindingCode : '';
  const reviewedFindingCount = problems.filter((problem) => Boolean(findingReviewStates[problem.code])).length;
  const pendingFindingCount = Math.max(0, problems.length - reviewedFindingCount);
  const phaseTimings = displayResult.phase_timings_ms || displayResult.detection_flow?.phase_timings_ms || {};
  const negationCount = (displayResult.sentence_profile?.negation_markers || []).length;
  const comparisonRows = Array.isArray(displayResult.case_comparison?.rows) ? displayResult.case_comparison.rows : [];
  const isComparisonDeferred = displayResult.case_comparison?.status === 'deferred';
  const safetyLabel = !problems.length || maxSeverity === null
    ? 'ยังสรุปลำดับการทบทวนไม่ได้'
    : maxSeverity >= 4
      ? 'ต้องทบทวนโดยเร่งด่วน'
      : maxSeverity === 3
        ? 'ควรทบทวนเพิ่มเติม'
        : 'ติดตามตามบริบทของเคส';
  const safetyTone = !problems.length || maxSeverity === null ? 'text-slate-100' : maxSeverity >= 4 ? 'text-red-300' : maxSeverity === 3 ? 'text-amber-300' : 'text-slate-100';

  const renderTool = (tool) => {
    const priority = tool.priority || tool.urgency;
    const tone = ['mandatory', 'critical'].includes(String(priority || '').toLowerCase()) ? 'error' : String(priority || '').toLowerCase() === 'high' ? 'warning' : 'neutral';
    return (
      <div className="rounded-lg bg-white p-3 dark:bg-slate-900" key={tool.name}>
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="font-semibold text-on-surface">{tool.name}</div>
          {priority && <StatusBadge label={priority} tone={tone} />}
        </div>
        <div className="mt-1 text-sm leading-relaxed text-on-surface-variant">{tool.reason}</div>
      </div>
    );
  };

  const scrollToSection = (id) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <div className="page-enter space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200/80 bg-white px-4 py-3 shadow-sm dark:border-slate-800 dark:bg-slate-900/80">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-1 font-bold text-teal-800 dark:bg-teal-950/50 dark:text-teal-200">
            <span aria-hidden="true" className="material-symbols-outlined text-[15px]">timer</span>
            เวลาจริง: L1 {formatDurationMs(phaseTimings.l1)}
          </span>
          <span className="rounded-full bg-slate-100 px-2.5 py-1 font-semibold tabular-nums text-on-surface-variant dark:bg-slate-800">
            L2 {displayResult.detection_info?.l2_applied ? formatDurationMs(phaseTimings.l2) : 'ไม่ได้เรียก'}
          </span>
          <span className="rounded-full bg-slate-100 px-2.5 py-1 font-semibold tabular-nums text-on-surface-variant dark:bg-slate-800">
            ค้นคืน {formatDurationMs(phaseTimings.retrieval)}
          </span>
          <span className="rounded-full bg-slate-100 px-2.5 py-1 font-semibold tabular-nums text-on-surface dark:bg-slate-800">
            รวม {formatDurationMs(phaseTimings.total || (Number(displayResult.execution_time || 0) * 1000))}
          </span>
          <span className="rounded-full bg-slate-100 px-2.5 py-1 font-semibold tabular-nums text-on-surface-variant dark:bg-slate-800">
            บริบทปฏิเสธ {negationCount} จุด
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <button type="button" onClick={() => scrollToSection('problems-section')} className="rounded-lg bg-slate-100 px-2.5 py-1.5 font-semibold text-on-surface hover:bg-teal-50 hover:text-teal-800 dark:bg-slate-800 dark:hover:bg-teal-950/40">02 ประเด็น</button>
          <button type="button" onClick={() => scrollToSection('evidence-section')} className="rounded-lg bg-slate-100 px-2.5 py-1.5 font-semibold text-on-surface hover:bg-teal-50 hover:text-teal-800 dark:bg-slate-800 dark:hover:bg-teal-950/40">03 แผน & หลักฐาน</button>
          <button type="button" onClick={() => scrollToSection('audit-finalize-section')} className="rounded-lg bg-slate-100 px-2.5 py-1.5 font-semibold text-on-surface hover:bg-teal-50 hover:text-teal-800 dark:bg-slate-800 dark:hover:bg-teal-950/40">04 ทบทวนวิชาชีพ</button>
          <a href="#/keywords" className="rounded-lg border border-slate-200 px-2.5 py-1.5 font-semibold text-teal-800 hover:bg-teal-50 dark:border-slate-700 dark:text-teal-300 dark:hover:bg-teal-950/30">บริบทภาษา</a>
          <a href="#/case-visualizations" className="rounded-lg border border-slate-200 px-2.5 py-1.5 font-semibold text-teal-800 hover:bg-teal-50 dark:border-slate-700 dark:text-teal-300 dark:hover:bg-teal-950/30">กราฟเคส</a>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1.35fr)_minmax(300px,0.65fr)]">
        <section className="rounded-lg bg-surface-container-low p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="text-xs font-semibold text-teal-700 dark:text-teal-300">Assessment summary</div>
              <h2 className="mt-1 font-headline text-xl font-bold text-on-surface">สรุปการประเมินเคส</h2>
            </div>
            <StatusBadge label={displayResult.served_from_cache ? 'ผลการประมวลผลที่เก็บไว้' : 'ผลจาก runtime ปัจจุบัน'} tone="live" />
          </div>
          <p className="mt-4 max-w-4xl text-sm leading-relaxed text-on-surface">{resultInterpretation(displayResult)}</p>
          <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <MetricTile label="ประเด็นที่พบ" value={metrics.accepted_count ?? problems.length} hint="รายการที่ผ่านเกณฑ์ระบบ" tone="bg-white dark:bg-slate-900" onClick={() => scrollToSection('problems-section')} />
            <MetricTile label="ต้องทบทวน" value={reviewCount} hint="รายการที่ควรอ่านร่วมกับหลักฐาน" tone={reviewCount ? 'bg-amber-50 dark:bg-amber-950/40' : 'bg-white dark:bg-slate-900'} onClick={() => scrollToSection((displayResult.filtered_out || []).length ? 'filtered-section' : 'problems-section')} />
            <MetricTile label="หลักฐาน" value={metrics.retrieved_docs_count ?? displayResult.retrieved_docs_count ?? displayResult.retrieved_docs?.length ?? '—'} hint="เอกสารและแนวทางที่ค้นคืน" tone="bg-white dark:bg-slate-900" onClick={() => scrollToSection('evidence-section')} />
            <MetricTile label="น้ำหนักรหัสสูงสุด" value={maxSeverity ?? '—'} hint={`taxonomy 1–5 · ${highSeverityCount} รายการน้ำหนัก ≥ 4`} tone={maxSeverity === null ? 'bg-white dark:bg-slate-900' : severityStyle(maxSeverity).soft} onClick={() => scrollToSection('safety-section')} />
          </div>
        </section>

        <aside className="rounded-lg bg-[#0d2734] p-5 text-white sm:p-6" id="safety-section">
          <div className="flex items-center justify-between gap-3">
            <div className="text-sm font-semibold text-slate-300">ลำดับการทบทวนจาก taxonomy</div>
            <span aria-hidden="true" className="material-symbols-outlined text-teal-300">health_and_safety</span>
          </div>
          <div className={`mt-5 font-headline text-2xl font-bold ${safetyTone}`}>{safetyLabel}</div>
          <p className="mt-3 text-sm leading-relaxed text-slate-300">{problems.length ? 'อ้างอิงน้ำหนักรหัสใน taxonomy เพื่อจัดลำดับการทบทวน ไม่ใช่คะแนนอาการ ความเสี่ยงฆ่าตัวตาย หรือข้อวินิจฉัย ผู้ปฏิบัติงานยังต้องประเมินความปลอดภัยจากข้อมูลจริง' : 'ระบบไม่พบสัญญาณจากข้อความที่ให้ แต่ไม่เท่ากับยืนยันว่าปลอดภัย ผู้ปฏิบัติงานยังต้องประเมินความเสี่ยงจากข้อมูลจริง'}</p>
          <div className="mt-5 grid grid-cols-2 gap-3 border-t border-white/10 pt-4 text-sm">
            <div><span className="block text-xs text-slate-400">รหัสน้ำหนัก ≥ 4</span><strong className="mt-1 block text-xl tabular-nums">{highSeverityCount}</strong></div>
            <div><span className="block text-xs text-slate-400">Review load</span><strong className="mt-1 block text-xl tabular-nums">{reviewCount}</strong></div>
          </div>
        </aside>
      </div>

      {(isComparisonDeferred || comparisonRows.length >= 2) && (
        <section className="rounded-xl border border-slate-200/85 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900/80 sm:p-5" aria-labelledby="paired-runtime-compare-heading">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs font-bold uppercase tracking-wider text-teal-700 dark:text-teal-300">
                Real Paired Comparison · {displayResult.case_comparison?.family || displayResult.effective_strategy}
              </div>
              <h2 className="mt-0.5 font-headline text-base font-bold text-on-surface" id="paired-runtime-compare-heading">
                ผลเปรียบเทียบ Baseline vs H2L บนเคสนี้โดยตรง
              </h2>
            </div>
            {isComparisonDeferred && onRunPairedComparison && (
              <button
                type="button"
                disabled={comparisonLoading || reviewDisabled}
                onClick={onRunPairedComparison}
                className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-[#0d2734] px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-[#163b4d] disabled:cursor-not-allowed disabled:opacity-55 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600"
              >
                <span aria-hidden="true" className={`material-symbols-outlined text-[17px] ${comparisonLoading ? 'animate-spin' : ''}`}>
                  {comparisonLoading ? 'progress_activity' : 'compare_arrows'}
                </span>
                {comparisonLoading ? 'กำลังรันคู่เทียบจริง…' : 'รันคู่เทียบ Baseline vs H2L จริงของเคสนี้'}
              </button>
            )}
          </div>

          {isComparisonDeferred ? (
            <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">
              โหมดรันเร็วประมวลผลเฉพาะวิธีที่คุณเลือก ({displayResult.effective_strategy || displayResult.requested_strategy}) เพื่อลดเวลารอ Cross-Encoder ซ้ำราว 18 วินาที คุณสามารถกดปุ่มด้านขวาเพื่อรันคู่เทียบจริงจาก backend เมื่อต้องการเปรียบเทียบเฉพาะเคสนี้ได้ทันที
            </p>
          ) : (
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {comparisonRows.slice(0, 2).map((row) => (
                <div
                  key={row.strategy}
                  className={`rounded-lg border p-3 ${row.group === 'H2L-enhanced' ? 'border-teal-600/35 bg-teal-50/45 dark:border-teal-400/30 dark:bg-teal-950/25' : 'border-slate-200 bg-slate-50/70 dark:border-slate-800 dark:bg-slate-800/50'}`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <strong className="text-sm font-bold text-on-surface">{row.group} ({row.strategy})</strong>
                    <StatusBadge label={row.errors?.length ? 'มีข้อจำกัด' : 'ประมวลผลจริง'} tone={row.errors?.length ? 'warning' : 'live'} />
                  </div>
                  <dl className="mt-2.5 grid grid-cols-3 gap-2 text-xs tabular-nums">
                    <div><dt className="text-on-surface-variant">เอกสาร</dt><dd className="mt-0.5 font-bold text-on-surface">{row.docs_returned ?? 0} รายการ</dd></div>
                    <div><dt className="text-on-surface-variant">เวลาค้นคืน</dt><dd className="mt-0.5 font-bold text-on-surface">{formatDurationMs(row.retrieval_time_ms)}</dd></div>
                    <div><dt className="text-on-surface-variant">คะแนนเฉลี่ย</dt><dd className="mt-0.5 font-bold text-on-surface">{formatNumber(row.avg_retrieval_score, 3)}</dd></div>
                  </dl>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.35fr)_minmax(300px,0.65fr)]">
        <section className="rounded-lg bg-surface-container-low p-5 sm:p-6" id="problems-section">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-headline text-lg font-bold">ประเด็นปัญหาและความต้องการ</h2>
              <p className="mt-1 text-sm text-on-surface-variant">เปิดแต่ละรายการเพื่อดูเหตุผล ระบุผลการทบทวน และเชื่อมโยงหลักฐาน</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <StatusBadge label={`${problems.length} รายการ`} tone={problems.length ? 'live' : 'neutral'} />
              <StatusBadge label={pendingFindingCount ? `ค้างทบทวน ${pendingFindingCount}` : 'ทบทวนครบแล้ว'} tone={pendingFindingCount ? 'warning' : 'live'} />
            </div>
          </div>
          <div className="space-y-3">
            {problems.length ? problems.map((problem) => (
              <ProblemCard
                active={activeFindingCode === problem.code}
                disabled={reviewDisabled}
                key={problem.code}
                onFocus={setFocusedFindingCode}
                onReviewChange={onFindingReviewChange}
                problem={problem}
                reviewState={findingReviewStates[problem.code] || 'pending'}
              />
            )) : (
              <div className="rounded-lg bg-white p-5 text-sm text-on-surface-variant dark:bg-slate-900">ระบบไม่พบประเด็นที่ผ่านเกณฑ์ในเคสนี้ ควรพิจารณาข้อมูลต้นฉบับและบริบทเพิ่มเติม</div>
            )}
          </div>

          {(displayResult.filtered_out || []).length > 0 && (
            <div className="mt-6 border-t border-slate-200 pt-5 dark:border-slate-800" id="filtered-section">
              <details className="clinical-details group" open>
                <summary className="flex min-h-11 cursor-pointer items-center justify-between gap-3 text-sm font-bold text-on-surface focus-visible:outline-none">
                  <span className="flex items-center gap-2">
                    <span aria-hidden="true" className="material-symbols-outlined text-[20px] text-amber-600">filter_alt_off</span>
                    <span>รายการที่คัดออก (Filtered Out) · {displayResult.filtered_out.length} รายการ</span>
                  </span>
                  <span aria-hidden="true" className="details-chevron material-symbols-outlined text-slate-500 transition-transform">expand_more</span>
                </summary>
                <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">
                  ประเด็นที่ระบบตรวจพบคำสำคัญแต่ถูกคัดออกด้วยบริบท (ปฏิเสธ / อดีต / เป็นของบุคคลอื่น) สามารถเปิดดูเหตุผลการคัดออกได้
                </p>
                <div className="mt-4 space-y-3">
                  {displayResult.filtered_out.map((problem) => (
                    <FilteredProblemCard key={problem.code} problem={problem} />
                  ))}
                </div>
              </details>
            </div>
          )}
        </section>

        <aside className="space-y-4">
          <section className="rounded-lg bg-surface-container-low p-5">
            <div className="flex items-center gap-2">
              <span aria-hidden="true" className="material-symbols-outlined text-[20px] text-teal-700 dark:text-teal-300">assignment</span>
              <h2 className="font-headline font-bold">เครื่องมือประเมินที่แนะนำ</h2>
            </div>
            <div className="mt-4 space-y-3">
              {topTools.length ? topTools.map(renderTool) : <div className="text-sm text-on-surface-variant">ยังไม่มีเครื่องมือที่ระบบแนะนำ</div>}
            </div>
            {extraTools.length > 0 && (
              <details className="clinical-details mt-3">
                <summary className="flex min-h-11 items-center justify-between gap-3 rounded-lg px-2 text-sm font-semibold text-teal-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-teal-300">
                  <span>ดูเครื่องมือเพิ่มเติม {extraTools.length} รายการ</span>
                  <span aria-hidden="true" className="details-chevron material-symbols-outlined transition-transform">expand_more</span>
                </summary>
                <div className="mt-2 space-y-3">{extraTools.map(renderTool)}</div>
              </details>
            )}
          </section>

          <section className="rounded-lg bg-surface-container-low p-5">
            <div className="flex items-center gap-2">
              <span aria-hidden="true" className="material-symbols-outlined text-[20px] text-slate-500">tune</span>
              <h2 className="font-headline font-bold">วิธีที่ใช้วิเคราะห์</h2>
            </div>
            <div className="mt-3 rounded-lg bg-white p-3 dark:bg-slate-900">
              <div className="font-semibold text-on-surface">{displayResult.strategy_profile?.label || displayResult.effective_strategy || displayResult.requested_strategy}</div>
              <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">{displayResult.strategy_profile?.execution_note || displayResult.strategy_note}</p>
              <dl className="mt-3 space-y-2 border-t border-slate-200 pt-3 text-xs dark:border-slate-700">
                <div className="flex items-start justify-between gap-3"><dt className="text-on-surface-variant">L2 model</dt><dd className="break-all text-right font-semibold text-on-surface">{displayResult.model_provenance?.effective_l2_model || 'ไม่ได้เรียกในเคสนี้'}</dd></div>
                <div className="flex items-start justify-between gap-3"><dt className="text-on-surface-variant">Embedding</dt><dd className="break-all text-right font-semibold text-on-surface">{displayResult.model_provenance?.embedding_model || 'N/A'}</dd></div>
                <div className="flex items-start justify-between gap-3"><dt className="text-on-surface-variant">Reranker</dt><dd className="break-all text-right font-semibold text-on-surface">{displayResult.model_provenance?.rerank_model || 'N/A'}</dd></div>
              </dl>
            </div>
          </section>
        </aside>
      </div>

      <a className="flex min-h-12 items-center justify-between gap-3 rounded-lg border border-teal-600/30 bg-teal-50 px-5 py-4 text-sm font-semibold text-teal-800 dark:bg-teal-950/30 dark:text-teal-200" href="#/case-visualizations"><span>เปิดกราฟและรายละเอียดของเคสนี้</span><span className="material-symbols-outlined" aria-hidden="true">arrow_forward</span></a>

      <SocialWorkCarePlanSection carePlan={displayResult.care_plan} />

      <EvidenceSection activeFindingCode={activeFindingCode} displayResult={displayResult} onClearFinding={() => setFocusedFindingCode('')} />

      <details className="clinical-details rounded-lg bg-surface-container-low p-4 sm:p-5">
        <summary className="flex min-h-11 items-center justify-between gap-3 font-semibold text-on-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">
          <span className="flex items-center gap-2"><span aria-hidden="true" className="material-symbols-outlined text-[20px] text-slate-500">data_object</span>รายละเอียดทางเทคนิค</span>
          <span aria-hidden="true" className="details-chevron material-symbols-outlined transition-transform">expand_more</span>
        </summary>
        <div className="mt-4"><CandidateFilterPanel displayResult={displayResult} /></div>
      </details>
    </div>
  );
}

function KeywordsTab({ displayResult }) {
  const analysis = displayResult.keyword_analysis || {};
  const rows = (analysis.rows || []).map((row) => ({ ...row, keywords: row.keywords || row.matched_keywords || [] }));
  const profile = displayResult.sentence_profile || {};
  const roles = profile.actor_roles || {};
  const agents = roles.agents || [];
  const targets = roles.targets || [];
  const actions = roles.actions || [];
  const events = profile.events || [];
  const polarityRows = displayResult.polarity_effect?.rows || [];
  const candidateRows = [
    ...(displayResult.problems || []).map((row) => ({ ...row, keywords: row.keywords || row.matched_keywords || [], decision: 'accepted' })),
    ...(displayResult.filtered_out || []).map((row) => ({ ...row, keywords: row.keywords || row.matched_keywords || [], decision: 'filtered' })),
  ];
  const caseText = displayResult.case_description || '';
  const eventById = new Map(events.map((event) => [event.event_id, event]));
  const supportEntries = [];
  const uniqueProblemSummaries = (items) => {
    const seen = new Set();
    return items.filter((item) => {
      const key = `${item.code}-${item.decision}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  };
  const uniquePolarityRows = (items) => {
    const seen = new Set();
    return items.filter((item, index) => {
      const key = `${item.code}-${item.event_id || ''}-${item.actor || ''}-${item.action || ''}-${item.target || ''}-${index}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  };

  const addSupportEntry = (support, event, type, label, detail) => {
    const start = Number(support?.start);
    const end = Number(support?.end);
    if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) return;
    supportEntries.push({
      type,
      label,
      detail,
      start,
      end,
      value: caseText.slice(start, end),
      eventId: event?.event_id || '',
      supportId: support?.id || '',
      supportLabel: support?.label || '',
      relatedEventSeed: event ? [event] : [],
      roleSource: `${type}:${support?.id || `${start}-${end}`}`,
    });
  };

  events.forEach((event) => {
    (event.agent_mentions || []).forEach((mention) => addSupportEntry(
      mention,
      event,
      'agent',
      'Agent',
      'บทบาทผู้กระทำหรือผู้ที่เป็นต้นทางของ action ใน clause ที่ระบบจับได้',
    ));
    (event.target_mentions || []).forEach((mention) => addSupportEntry(
      mention,
      event,
      'target',
      'Target',
      'บทบาทผู้ถูกกระทำหรือผู้ที่ได้รับผลจากเหตุการณ์ในประโยคนี้',
    ));
    (event.participant_mentions || []).forEach((mention) => addSupportEntry(
      mention,
      event,
      'participant',
      'Participant',
      'ผู้มีส่วนร่วมในเหตุการณ์ความขัดแย้งร่วมกันทั้งสองฝ่าย (mutual)',
    ));
    (event.action_mentions || []).forEach((mention) => addSupportEntry(
      mention,
      event,
      'action',
      'Action',
      'คำกริยาหลักที่เชื่อมความสัมพันธ์ระหว่างผู้กระทำกับผู้ถูกกระทำใน event นี้',
    ));
  });

  (roles.mentions || []).forEach((mention) => {
    const start = Number(mention?.start);
    const end = Number(mention?.end);
    if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) return;
    const matchingEvents = events.filter((event) => (
      (event.agent_mentions || []).some((entry) => entry.mention_id === mention.mention_id)
      || (event.target_mentions || []).some((entry) => entry.mention_id === mention.mention_id)
      || (event.participant_mentions || []).some((entry) => entry.mention_id === mention.mention_id)
    ));
    if (matchingEvents.length) return;
    const rolesForMention = mention.roles || [];
    if (!rolesForMention.some((role) => role === 'agent' || role === 'target' || role === 'reporter') && !mention.is_reporter) return;
    const mentionType = 'mention';
    supportEntries.push({
      ...mentionPresentation(mention),
      start,
      end,
      value: caseText.slice(start, end),
      eventId: '',
      supportId: mention.mention_id || '',
      supportLabel: mention.mention_text || mention.label || mention.normalized || '',
      relatedEventSeed: [],
      roleSource: `${mentionType}:${mention.mention_id || `${start}-${end}`}`,
    });
  });

  const supportTokensBySpan = new Map();
  supportEntries.forEach((entry) => {
    const key = `${entry.type}-${entry.start}-${entry.end}`;
    const existing = supportTokensBySpan.get(key);
    if (existing) {
      const nextEvents = [...existing.relatedEvents];
      entry.relatedEventSeed.forEach((event) => {
        if (event?.event_id && !nextEvents.some((existingEvent) => existingEvent.event_id === event.event_id)) {
          nextEvents.push(event);
        }
      });
      supportTokensBySpan.set(key, { ...existing, relatedEvents: nextEvents });
      return;
    }
    supportTokensBySpan.set(key, {
      ...entry,
      relatedEvents: [...entry.relatedEventSeed],
    });
  });

  const negationTokens = (profile.negation_markers || []).flatMap((value) => (
    findAllSpanOccurrences(caseText, value).map((span, index) => ({
      type: 'negation',
      value: caseText.slice(span.start, span.end),
      label: 'Negation',
      detail: 'คำปฏิเสธที่อาจลดน้ำหนักหรือกรองบาง candidate ออกจากผลสุดท้าย',
      start: span.start,
      end: span.end,
      relatedEvents: [],
      relatedPolarity: polarityRows.filter((row) => (
        (Number(row.gate || 1) < 1 || row.decision === 'filtered')
        && (row.explanation?.includes(value) || (row.trigger_terms || []).includes(value))
      )),
      relatedProblems: candidateRows
        .filter((row) => (
          row.polarity_negated
          && (row.polarity_reason?.includes(value) || (row.polarity_negated_terms || []).includes(value))
        ))
        .map((row) => ({
          code: row.code,
          name: row.name,
          confidence: row.confidence_after_polarity ?? row.confidence,
          decision: row.decision,
          reasoning: row.polarity_reason || row.reasoning || row.validation_notes,
        })),
      negationKey: `${value}-${index}`,
    }))
  ));

  const keywordTokens = candidateRows.flatMap((row, rowIndex) => (
    (row.matched_spans || []).map((span, spanIndex) => {
      const start = Number(span?.start);
      const end = Number(span?.end);
      if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) return null;
      const relatedEvents = [];
      const eventId = polarityRows.find((item) => item.code === row.code)?.event_id;
      if (eventId && eventById.has(eventId)) relatedEvents.push(eventById.get(eventId));
      events.forEach((event) => {
        if (spanOverlaps(start, end, Number(event.span_start || 0), Number(event.span_end || 0))) {
          if (!relatedEvents.some((existingEvent) => existingEvent.event_id === event.event_id)) relatedEvents.push(event);
        }
      });
      return {
        type: 'keyword',
        value: caseText.slice(start, end),
        label: 'Keyword',
        detail: 'คำสำคัญเชิง lexical ที่ detector ใช้เป็นสัญญาณตั้งต้นก่อนเช็คบริบทและ polarity',
        start,
        end,
        relatedEvents,
        relatedPolarity: polarityRows.filter((item) => item.code === row.code),
        relatedProblems: [{
          code: row.code,
          name: row.name,
          confidence: row.confidence,
          decision: row.decision,
          reasoning: row.reasoning || row.validation_notes,
        }],
        keywordKey: `${row.code}-${rowIndex}-${spanIndex}`,
      };
    }).filter(Boolean)
  ));

  // Some detectors record one long evidence span for several matched keywords.
  // Keep each exact occurrence selectable, including the shorter overlapping term.
  (analysis.unique_keywords || []).forEach((keyword) => {
    findAllSpanOccurrences(caseText, keyword).forEach(({ start, end }) => {
      if (keywordTokens.some((token) => token.start === start && token.end === end)) return;
      const linked = candidateRows.filter((row) => row.keywords.includes(keyword));
      keywordTokens.push({
        type: 'keyword', value: caseText.slice(start, end), label: 'Keyword', start, end,
        detail: 'คำสำคัญที่ตัวตรวจจับบันทึกไว้ เลือกดูแยกได้แม้ซ้อนกับคำที่ยาวกว่าในข้อความ',
        relatedEvents: events.filter((event) => spanOverlaps(start, end, Number(event.span_start), Number(event.span_end))),
        relatedProblems: uniqueProblemSummaries(linked),
        relatedPolarity: polarityRows.filter((row) => linked.some((problem) => problem.code === row.code)),
      });
    });
  });

  const lexicalTokens = [
    ...Array.from(supportTokensBySpan.values()).map((token) => {
      const relatedProblems = candidateRows
        .filter((row) => (
          (row.polarity_event_id && token.relatedEvents.some((event) => event.event_id === row.polarity_event_id))
          || (row.matched_spans || []).some((span) => spanOverlaps(token.start, token.end, Number(span.start || 0), Number(span.end || 0)))
          || (row.evidence_spans || []).some((span) => spanOverlaps(token.start, token.end, Number(span.start || 0), Number(span.end || 0)))
        ))
        .map((row) => ({
          code: row.code,
          name: row.name,
          confidence: row.confidence,
          decision: row.decision,
          reasoning: row.reasoning || row.validation_notes,
        }));
      const relatedPolarity = uniquePolarityRows(polarityRows.filter((row) => (
        (row.event_id && token.relatedEvents.some((event) => event.event_id === row.event_id))
        || (
          !row.event_id
          && (
            (token.type === 'agent' && row.actor === token.value)
            || (token.type === 'target' && row.target === token.value)
            || (token.type === 'action' && row.action === token.value)
          )
        )
      )));
      return {
        ...token,
        relatedProblems: uniqueProblemSummaries(relatedProblems),
        relatedPolarity,
      };
    }),
    ...negationTokens,
    ...keywordTokens,
  ];
  const inspectTokens = lexicalTokens.map((token, index) => ({ ...token, tokenKey: `${token.type}-${token.start}-${token.end}-${index}` }));
  const tokenizedParts = tokenizeCaseText(caseText, inspectTokens).map((token, index) => {
    const tokenKey = token.tokenKey || `plain-${index}`;
    if (token.type === 'plain') return { ...token, tokenKey };
    if (token.type === 'mention') return { ...token, tokenKey, relatedEvents: [] };

    let contextNote = null;
    let filteredRelatedEvents = token.relatedEvents || [];

    if (!filteredRelatedEvents.length) {
      filteredRelatedEvents = events.filter((event) => (
        Number.isFinite(Number(event.span_start))
        && Number.isFinite(Number(event.span_end))
        && spanOverlaps(token.start, token.end, Number(event.span_start), Number(event.span_end))
      ));
    }

    if (filteredRelatedEvents.length) {
      const roleMatches = filteredRelatedEvents.some((event) => {
        if (token.type === 'agent') {
          return (event.agent_mentions || []).some((mention) => spanOverlaps(token.start, token.end, Number(mention.start || 0), Number(mention.end || 0)));
        }
        if (token.type === 'target') {
          return (event.target_mentions || []).some((mention) => spanOverlaps(token.start, token.end, Number(mention.start || 0), Number(mention.end || 0)));
        }
        if (token.type === 'participant') {
          return (event.participant_mentions || []).some((mention) => spanOverlaps(token.start, token.end, Number(mention.start || 0), Number(mention.end || 0)));
        }
        if (token.type === 'action') {
          return (event.action_mentions || []).some((mention) => spanOverlaps(token.start, token.end, Number(mention.start || 0), Number(mention.end || 0)));
        }
        return true;
      });

      if (!roleMatches && token.type !== 'keyword' && token.type !== 'negation') {
        contextNote = `occurrence นี้อยู่ใกล้ event จริง แต่ไม่ได้ทำหน้าที่เป็น ${token.label} หลักของ event นั้น`;
      }
    }

    return {
      ...token,
      tokenKey,
      contextNote,
      relatedEvents: filteredRelatedEvents
    };
  });
  const interactiveTokens = tokenizedParts.filter((token) => token.type !== 'plain');
  const matchedKeywords = analysis.unique_keywords || [];
  const caseKey = `${displayResult.case_id || 'no-case'}::${displayResult.case_description || ''}`;
  const [tokenSelection, setTokenSelection] = useState({ caseKey: '', tokenKey: null });
  const [eventSelection, setEventSelection] = useState({ caseKey: '', index: 0 });
  const [detectorSortMode, setDetectorSortMode] = useState('result');
  const [detectorGroupState, setDetectorGroupState] = useState({ scope: '', groups: {} });
  const selectedTokenKey = tokenSelection.caseKey === caseKey ? tokenSelection.tokenKey : null;
  const selectedEventIndex = eventSelection.caseKey === caseKey ? eventSelection.index : 0;
  const activeToken = tokenSelection.caseKey === caseKey
    ? interactiveTokens.find((token) => token.tokenKey === selectedTokenKey) || inspectTokens.find((token) => token.tokenKey === selectedTokenKey) || null
    : interactiveTokens[0] || null;
  const roleContext = caseRoleContext(profile, activeToken, events[selectedEventIndex]);
  const selectLexicalToken = (token) => {
    setTokenSelection({ caseKey, tokenKey: token.tokenKey });
    const index = events.findIndex((event) => token.relatedEvents?.some((linked) => linked.event_id === event.event_id));
    if (index >= 0) setEventSelection({ caseKey, index });
  };
  const selectLexicalEvent = (index) => {
    setEventSelection({ caseKey, index });
    setTokenSelection({ caseKey, tokenKey: null });
  };
  const sortedDetectorRows = [...rows].sort((a, b) => {
    if (detectorSortMode === 'category') {
      return problemCodeGroup(a.code).localeCompare(problemCodeGroup(b.code), undefined, { numeric: true })
        || String(a.code || '').localeCompare(String(b.code || ''), undefined, { numeric: true })
        || Number(b.confidence || 0) - Number(a.confidence || 0);
    }
    return Number(b.confidence || 0) - Number(a.confidence || 0)
      || String(a.code || '').localeCompare(String(b.code || ''), undefined, { numeric: true });
  });
  const detectorGroups = (() => {
    const grouped = new Map();
    sortedDetectorRows.forEach((row) => {
      const group = problemCodeGroup(row.code);
      if (!grouped.has(group)) grouped.set(group, []);
      grouped.get(group).push(row);
    });
    return Array.from(grouped.entries()).map(([group, items]) => ({ group, items }));
  })();
  const detectorGroupScope = `${caseKey}::${detectorSortMode}`;
  const collapsedDetectorGroups = detectorGroupState.scope === detectorGroupScope ? detectorGroupState.groups : {};
  const toggleDetectorGroup = (group) => {
    setDetectorGroupState((current) => {
      const groups = current.scope === detectorGroupScope ? current.groups : {};
      return { scope: detectorGroupScope, groups: { ...groups, [group]: !groups[group] } };
    });
  };

  const setAllDetectorGroups = (collapsed) => {
    const next = {};
    detectorGroups.forEach(({ group }) => {
      next[group] = collapsed;
    });
    setDetectorGroupState({ scope: detectorGroupScope, groups: next });
  };

  const renderDetectorCard = (row) => (
    <div key={row.code} className="rounded-xl bg-surface-container-lowest p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <div className="font-headline text-base font-extrabold text-teal-700">{row.code}</div>
            <span className="rounded bg-surface-container-low px-2 py-0.5 text-[10px] font-bold uppercase text-on-surface-variant">group {problemCodeGroup(row.code)}</span>
          </div>
          <p className="mt-1 break-words text-sm font-semibold leading-snug text-on-surface">{row.name}</p>
        </div>
        <span className="rounded-lg bg-surface-container-low px-2.5 py-1 text-xs font-bold text-on-surface">detector {formatDetectorScore(row.confidence)}</span>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {(row.keywords || []).length ? (row.keywords || []).map((keyword) => (
          <span className="rounded-lg bg-teal-100 px-2.5 py-1 text-[11px] font-bold text-teal-950 dark:bg-teal-950/60 dark:text-teal-100" key={`${row.code}-${keyword}`}>
            {keyword}
          </span>
        )) : <span className="text-xs text-on-surface-variant">No keyword match</span>}
      </div>
      {row.reasoning && <p className="mt-3 text-xs leading-relaxed text-on-surface-variant">{compactText(row.reasoning, 180)}</p>}
    </div>
  );

  return (
    <div className="space-y-6">
      <section className="space-y-6">
        <div className="rounded-xl bg-surface-container-lowest p-6">
          <LexicalEvidenceReader caseId={displayResult.case_id} parts={tokenizedParts} tokens={inspectTokens} activeToken={activeToken} context={roleContext} profile={profile} events={events} onToken={selectLexicalToken} onEvent={selectLexicalEvent} keywords={matchedKeywords} />
          <details className="clinical-details mt-6">
            <summary className="flex min-h-11 cursor-pointer items-center justify-between gap-3 text-sm font-semibold"><span>รายการตรวจจับทั้งหมดของเคส · {rows.length} รายการ</span><span className="material-symbols-outlined" aria-hidden="true">expand_more</span></summary>
            <div className="mt-4 space-y-4">
            <div className="rounded-xl bg-surface-container-low p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Detector View</div>
                  <h2 className="mt-1 font-headline text-base font-bold text-on-surface">Keyword / Context Detection</h2>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge label={`${rows.length} rows`} tone={rows.length ? 'live' : 'neutral'} />
                  <button
                    className={`rounded-lg px-3 py-1.5 text-xs font-bold transition-colors ${detectorSortMode === 'result' ? 'bg-teal-600 text-white' : 'bg-surface-container-lowest text-on-surface hover:bg-surface-container'}`}
                    onClick={() => setDetectorSortMode('result')}
                    type="button"
                  >
                    ตามผลลัพธ์
                  </button>
                  <button
                    className={`rounded-lg px-3 py-1.5 text-xs font-bold transition-colors ${detectorSortMode === 'category' ? 'bg-teal-600 text-white' : 'bg-surface-container-lowest text-on-surface hover:bg-surface-container'}`}
                    onClick={() => setDetectorSortMode('category')}
                    type="button"
                  >
                    ตามกลุ่มรหัส
                  </button>
                  {detectorSortMode === 'category' && detectorGroups.length > 1 && (
                    <>
                      <button
                        className="rounded-lg bg-surface-container-lowest px-3 py-1.5 text-xs font-bold text-on-surface transition-colors hover:bg-surface-container"
                        onClick={() => setAllDetectorGroups(false)}
                        type="button"
                      >
                        ขยายทั้งหมด
                      </button>
                      <button
                        className="rounded-lg bg-surface-container-lowest px-3 py-1.5 text-xs font-bold text-on-surface transition-colors hover:bg-surface-container"
                        onClick={() => setAllDetectorGroups(true)}
                        type="button"
                      >
                        ย่อทั้งหมด
                      </button>
                    </>
                  )}
                </div>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">ค่าเริ่มต้นเรียงตามผลลัพธ์ของ detector; ถ้าต้องการอ่านเชิง taxonomy สามารถสลับเป็นกลุ่มรหัส เช่น 01, 02, 03 ได้</p>
              {sortedDetectorRows.length ? (
                detectorSortMode === 'category' ? (
                  <div className="mt-4 space-y-3">
                    {detectorGroups.map(({ group, items }) => {
                      const isCollapsed = collapsedDetectorGroups[group];
                      return (
                        <section key={`detector-group-${group}`} className="rounded-xl bg-surface-container-lowest p-4">
                          <button
                            className="flex w-full items-center justify-between gap-3 text-left"
                            onClick={() => toggleDetectorGroup(group)}
                            type="button"
                          >
                            <div>
                              <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Detector Group</div>
                              <h3 className="mt-1 font-headline text-sm font-bold text-on-surface">Group {problemCodeGroupLabel(group)}</h3>
                            </div>
                            <div className="flex items-center gap-2">
                              <span className="rounded-lg bg-surface-container-low px-2.5 py-1 text-[11px] font-bold text-on-surface">{items.length} rows</span>
                              <span aria-hidden="true" className="material-symbols-outlined text-on-surface-variant">{isCollapsed ? 'expand_more' : 'expand_less'}</span>
                            </div>
                          </button>
                          {!isCollapsed && (
                            <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                              {items.map(renderDetectorCard)}
                            </div>
                          )}
                        </section>
                      );
                    })}
                  </div>
                ) : (
                  <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                    {sortedDetectorRows.map(renderDetectorCard)}
                  </div>
                )
              ) : <p className="mt-4 text-sm text-on-surface-variant">No keyword rows yet.</p>}
            </div>
          </div>
          </details>
        </div>

        <details className="clinical-details rounded-xl bg-surface-container-low p-5">
          <summary className="flex min-h-11 cursor-pointer items-center justify-between gap-3 text-sm font-semibold"><span>การคัดกรองบริบทและคำปฏิเสธทั้งหมดของเคส</span><span className="material-symbols-outlined" aria-hidden="true">expand_more</span></summary>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-headline text-lg font-bold">เมื่อมี Sentence Polarity แล้วผลเปลี่ยนอย่างไร</h2>
              <p className="mt-1 text-sm text-on-surface-variant">{displayResult.polarity_effect?.interpretation || 'ยังไม่มี polarity effect'}</p>
            </div>
            <StatusBadge label={`${polarityRows.length} candidate rows`} />
          </div>
          <div className="mt-5 overflow-x-auto rounded-lg bg-surface-container-lowest">
            <div className="min-w-[620px]">
              <div className="grid grid-cols-[90px_1fr_110px_110px_100px] gap-3 bg-surface-container-high px-4 py-3 text-[10px] font-bold uppercase text-on-surface-variant">
                <span>Code</span>
                <span>Actor / Target / Action</span>
                <span>คะแนนก่อน Gate</span>
                <span>คะแนนหลัง Gate</span>
                <span>Decision</span>
              </div>
              {polarityRows.length ? polarityRows.map((row, index) => (
                <div key={`${row.code}-${index}`} className="grid grid-cols-[90px_1fr_110px_110px_100px] gap-3 px-4 py-4 text-sm">
                  <span className="font-headline font-extrabold text-teal-700">{row.code}</span>
                  <div>
                    <div className="font-semibold text-on-surface">{row.actor} → {row.action} → {row.target}</div>
                    <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">{row.explanation}</p>
                  </div>
                  <span>{formatNumber(row.before_confidence)}</span>
                  <span>{formatNumber(row.after_polarity_gate)}</span>
                  <span className={row.decision === 'filtered' ? 'font-bold text-yellow-700 dark:text-yellow-300' : 'font-bold text-teal-700'}>{row.decision}</span>
                </div>
              )) : <div className="px-4 py-5 text-sm text-on-surface-variant">ยังไม่มีผลจาก polarity gate</div>}
            </div>
          </div>
        </details>
      </section>
    </div>
  );
}

function vectorInterpretation(node, queryNode, edge) {
  if (!node) return 'เลือกหรือ hover ที่ node เพื่อดูรายละเอียด';
  if (node.type === 'query') return 'นี่คือข้อความเคสที่กำลังวิเคราะห์ ใช้เป็นจุดเริ่มต้นในการดูว่าระบบเชื่อมไปยังปัญหาและเอกสารใดบ้าง';
  const distance = node.semantic_distance_to_query ?? edge?.distance;
  const readableDistance = formatNumber(distance, 3);
  const readableScore = formatNumber(node.score, 3);
  if (node.type === 'document') {
    return `${node.id} เป็นเอกสารที่ระบบค้นคืน distance = 1 − cosine similarity ของ embedding ระหว่างข้อความเคสกับข้อความเอกสารที่ใช้ในแผนที่ ค่าต่ำแปลว่าใกล้กันในโมเดลนี้ ยังไม่ยืนยันความเกี่ยวข้องทางคลินิก ตอนนี้ distance=${readableDistance}, คะแนน retrieval=${readableScore}. ${node.explanation || ''}`;
  }
  return `${node.id} เป็นประเด็นที่ระบบเชื่อมโยง distance = 1 − cosine similarity ของ embedding ระหว่างข้อความเคสกับชื่อและคำสำคัญของประเด็น ค่านี้และคะแนน detector ใช้ประกอบการทบทวน ไม่ใช่โอกาสวินิจฉัย ตอนนี้ distance=${readableDistance}, คะแนน detector=${readableScore}. ${node.explanation || ''}`;
}

function prettyNodeId(id) {
  return String(id || '').replace(/^D_(\d+)$/, 'D$1');
}

function compactText(value, maxLength = 640) {
  const text = String(value || '').replace(/\s+/g, ' ').trim();
  if (!text) return '';
  return text.length > maxLength ? `${text.slice(0, maxLength).trim()}…` : text;
}

function nodeTypeLabel(type) {
  if (type === 'query') return 'Case Query';
  if (type === 'problem') return 'Problem Code';
  if (type === 'document') return 'Evidence Document';
  return type || 'Node';
}

const SEMANTIC_MAP_WIDTH = 1000;
const SEMANTIC_MAP_HEIGHT = 680;

function VectorScene({ nodes, edges, selectedNodeId, onSelectNode, retrievedDocs = [], problems = [] }) {
  const [showZones, setShowZones] = useState(true);
  const [showLinks, setShowLinks] = useState(true);
  const [showLabels, setShowLabels] = useState(true);
  const [showSignal, setShowSignal] = useState(true);
  const [layoutMode, setLayoutMode] = useState('result');
  const [manualPositions, setManualPositions] = useState({});
  const [dragNodeId, setDragNodeId] = useState(null);
  const [interactionNote, setInteractionNote] = useState('เลือก problem code หรือ evidence doc เพื่อดูระยะ semantic และเหตุผลประกอบ');

  const edgeColor = (edge) => {
    if (edge.edge_type === 'query-document') return '#38bdf8';
    if (edge.edge_type === 'problem-document') return '#a78bfa';
    return '#5eead4';
  };

  const nodeTone = (node) => {
    if (node.type === 'query') return { fill: '#0f1c2c', stroke: '#14b8a6', text: '#ffffff', chip: '#ccfbf1' };
    if (node.type === 'document') return { fill: '#e0f2fe', stroke: '#38bdf8', text: '#075985', chip: '#0ea5e9' };
    const severity = taxonomyWeight(node);
    if (severity === null) return { fill: '#e2e8f0', stroke: '#94a3b8', text: '#334155', chip: '#64748b' };
    if (severity >= 4) return { fill: '#fee2e2', stroke: '#ef4444', text: '#7f1d1d', chip: '#ef4444' };
    if (severity === 3) return { fill: '#fef9c3', stroke: '#eab308', text: '#713f12', chip: '#eab308' };
    return { fill: '#dcfce7', stroke: '#10b981', text: '#064e3b', chip: '#10b981' };
  };

  const positionedNodes = useMemo(() => {
    const queryNodes = nodes.filter((node) => node.type === 'query');
    const baseProblemNodes = nodes.filter((node) => node.type === 'problem');
    const baseDocumentNodes = nodes.filter((node) => node.type === 'document');
    const otherNodes = nodes.filter((node) => !['query', 'problem', 'document'].includes(node.type));
    const supportEdges = edges.filter((edge) => edge.edge_type === 'problem-document');
    const problemNodes = [...baseProblemNodes].sort((a, b) => {
      if (layoutMode === 'category') {
        return problemCodeGroup(a.code || a.id).localeCompare(problemCodeGroup(b.code || b.id), undefined, { numeric: true })
          || String(a.code || a.id).localeCompare(String(b.code || b.id), undefined, { numeric: true })
          || Number(b.score || 0) - Number(a.score || 0);
      }
      return Number(b.score || 0) - Number(a.score || 0)
        || String(a.code || a.id).localeCompare(String(b.code || b.id), undefined, { numeric: true });
    });
    const documentNodes = [...baseDocumentNodes].sort((a, b) => {
      const aDoc = evidenceDocument(a, retrievedDocs);
      const bDoc = evidenceDocument(b, retrievedDocs);
      if (layoutMode === 'category') {
        const aGroup = problemCodeGroup(aDoc?.matched_problem_evidence?.[0]?.code);
        const bGroup = problemCodeGroup(bDoc?.matched_problem_evidence?.[0]?.code);
        return aGroup.localeCompare(bGroup, undefined, { numeric: true })
          || Number(aDoc?.rank || a.rank || 999) - Number(bDoc?.rank || b.rank || 999);
      }
      return Number(aDoc?.rank || a.rank || 999) - Number(bDoc?.rank || b.rank || 999)
        || Number(b.score || 0) - Number(a.score || 0);
    });
    const problemY = Object.fromEntries(problemNodes.map((node, index) => {
      const y = problemNodes.length <= 1 ? 340 : 132 + (index * (416 / Math.max(1, problemNodes.length - 1)));
      return [node.id, y];
    }));
    const docsWithAnchor = [];
    const docsWithoutProblem = [];

    documentNodes.forEach((doc) => {
      const linkedProblemIds = supportEdges
        .filter((edge) => edge.target === doc.id || edge.source === doc.id)
        .map((edge) => (edge.target === doc.id ? edge.source : edge.target))
        .filter((id) => problemY[id] !== undefined);
      if (!linkedProblemIds.length) {
        docsWithoutProblem.push(doc);
        return;
      }
      const primaryProblemId = linkedProblemIds.sort((a, b) => problemY[a] - problemY[b])[0];
      docsWithAnchor.push({
        ...doc,
        primaryProblemId,
        primaryProblemY: problemY[primaryProblemId] || 340,
        rankOrder: Number(doc.rank) || 999,
      });
    });

    const spreadY = (index, total) => {
      if (total <= 1) return 340;
      return 132 + (index * (416 / Math.max(1, total - 1)));
    };
    const positionedDocs = [];
    const sortedAnchoredDocs = [...docsWithAnchor].sort((a, b) => (
      Number(a.primaryProblemY) - Number(b.primaryProblemY)
      || (layoutMode === 'category'
        ? problemCodeGroup(a.primaryProblemId).localeCompare(problemCodeGroup(b.primaryProblemId), undefined, { numeric: true })
        : 0)
      || Number(a.rankOrder) - Number(b.rankOrder)
      || String(a.id).localeCompare(String(b.id))
    ));
    sortedAnchoredDocs.forEach((doc, index) => {
      positionedDocs.push({
        ...doc,
        px: 850,
        py: spreadY(index, sortedAnchoredDocs.length || 1),
        width: 230,
        height: 70,
      });
    });
    docsWithoutProblem
      .sort((a, b) => (Number(a.rank) || 999) - (Number(b.rank) || 999) || String(a.id).localeCompare(String(b.id)))
      .forEach((doc, index) => {
        const offsetIndex = sortedAnchoredDocs.length + index;
        const totalDocs = sortedAnchoredDocs.length + docsWithoutProblem.length;
        positionedDocs.push({ ...doc, px: 850, py: spreadY(offsetIndex, totalDocs || 1), width: 230, height: 70 });
      });

    const mapped = [
      ...queryNodes.map((node) => ({ ...node, px: 112, py: 340, width: 170, height: 66 })),
      ...problemNodes.map((node) => ({ ...node, px: 460, py: problemY[node.id] || 340, width: 230, height: 78 })),
      ...positionedDocs,
      ...otherNodes.map((node, index) => ({ ...node, px: 460, py: 96 + index * 84, width: 180, height: 68 })),
    ].map((node) => {
      const manual = manualPositions[node.id];
      return manual ? { ...node, px: manual.x, py: manual.y } : node;
    });
    return mapped;
  }, [edges, layoutMode, manualPositions, nodes, retrievedDocs]);

  const byId = Object.fromEntries(positionedNodes.map((node) => [node.id, node]));
  const activeNode = selectedProjectedNode(positionedNodes, selectedNodeId);
  const selectionOutsideProjection = Boolean(selectedNodeId && !activeNode);
  const queryNode = positionedNodes.find((node) => node.type === 'query');
  const activeEdge = edges.find((edge) => edge.target === activeNode?.id || edge.source === activeNode?.id);
  const hasProblemDocumentLinks = edges.some((edge) => edge.edge_type === 'problem-document');
  const visibleEdges = showLinks
    ? edges.filter((edge) => byId[edge.source] && byId[edge.target] && !(hasProblemDocumentLinks && edge.edge_type === 'query-document'))
    : [];
  const activeEdges = visibleEdges.filter((edge) => edge.source === activeNode?.id || edge.target === activeNode?.id || activeNode?.type === 'query');
  const recordedDistances = positionedNodes.filter((node) => node.type !== 'query').map((node) => recordedNumber(node.semantic_distance_to_query)).filter((value) => value !== null);
  const averageDistance = recordedDistances.length ? recordedDistances.reduce((sum, value) => sum + value, 0) / recordedDistances.length : null;
  const activeDoc = evidenceDocument(activeNode, retrievedDocs);
  const activeProblem = activeNode?.type === 'problem'
    ? problems.find((problem) => String(problem.code) === String(activeNode.code || activeNode.id))
    : null;
  const linkedNodeIds = activeEdges
    .map((edge) => (edge.source === activeNode?.id ? edge.target : edge.source))
    .filter(Boolean);
  const linkedNodes = linkedNodeIds
    .map((id) => byId[id])
    .filter(Boolean);
  const nodeTitle = activeDoc?.title || activeProblem?.name || activeNode?.label || (selectionOutsideProjection
    ? 'รายการที่เลือกไม่มี embedding ในแผนที่ชุดนี้ ดูข้อความและค่าจริงใน Node List ด้านล่าง'
    : 'No node selected');
  const detailText = compactText(
    activeDoc?.content || activeDoc?.snippet || activeNode?.raw_text || activeProblem?.reasoning || activeNode?.explanation,
    activeDoc ? 980 : 520
  );
  const activeScore = activeDoc?.h2l_final_score ?? activeDoc?.score ?? activeProblem?.confidence ?? activeNode?.score;

  const edgeAnchor = (node, side) => {
    const x = side === 'source' ? node.px + node.width / 2 : node.px - node.width / 2;
    return { x, y: node.py };
  };

  const edgePath = (source, target) => {
    const sourceAnchor = edgeAnchor(source, 'source');
    const targetAnchor = edgeAnchor(target, 'target');
    const sourceX = sourceAnchor.x;
    const targetX = targetAnchor.x;
    const sourceY = sourceAnchor.y;
    const targetY = targetAnchor.y;
    const curve = sourceX < targetX ? 118 : -118;
    return `M ${sourceX} ${sourceY} C ${sourceX + curve} ${sourceY}, ${targetX - curve} ${targetY}, ${targetX} ${targetY}`;
  };

  const handleNodeFocus = (node, action = 'selected') => {
    onSelectNode?.(node.id);
    setInteractionNote(`${action} ${node.id}: ${node.label || node.type}`);
  };

  const pointFromEvent = (event) => {
    const point = event.currentTarget.createSVGPoint();
    const transform = event.currentTarget.getScreenCTM();
    if (!transform) return { x: SEMANTIC_MAP_WIDTH / 2, y: SEMANTIC_MAP_HEIGHT / 2 };
    point.x = event.clientX;
    point.y = event.clientY;
    return point.matrixTransform(transform.inverse());
  };

  const clampNodePosition = (node, point) => ({
    x: Math.max(node.width / 2 + 18, Math.min(SEMANTIC_MAP_WIDTH - node.width / 2 - 18, point.x)),
    y: Math.max(node.height / 2 + 18, Math.min(SEMANTIC_MAP_HEIGHT - node.height / 2 - 18, point.y)),
  });

  const handleNodeDragStart = (event, node) => {
    event.preventDefault();
    event.stopPropagation();
    setDragNodeId(node.id);
    handleNodeFocus(node, 'drag');
  };

  const handleMapPointerMove = (event) => {
    if (!dragNodeId) return;
    const node = byId[dragNodeId];
    if (!node) return;
    const point = pointFromEvent(event);
    setManualPositions((current) => ({ ...current, [dragNodeId]: clampNodePosition(node, point) }));
  };

  const draggedCount = Object.keys(manualPositions).length;
  const resetManualLayout = () => {
    setManualPositions({});
    setDragNodeId(null);
    setInteractionNote('คืนค่าแผนที่กลับสู่ layout มาตรฐานแล้ว');
  };

  const applyLayoutMode = (mode) => {
    setLayoutMode(mode);
    setManualPositions({});
    setInteractionNote(mode === 'category'
      ? 'จัดเรียงแผนที่ตามกลุ่มรหัสแล้ว'
      : 'จัดเรียงแผนที่ตามผลลัพธ์แล้ว');
  };

  return (
    <div className="overflow-hidden rounded-xl border border-outline-variant/25 bg-surface-container-lowest shadow-sm">
      <div className="border-b border-outline-variant/20 bg-surface-container-low p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="text-[10px] font-bold uppercase tracking-widest text-teal-700">Semantic Evidence Map</div>
            <h3 className="mt-1 font-headline text-xl font-extrabold text-on-surface">Case Meaning Network</h3>
            <p className="mt-1 text-sm leading-relaxed text-on-surface-variant">แสดงความคล้ายของ embedding จาก runtime ตำแหน่งบนหน้าจอจัดเป็นกลุ่มและลากได้ จึงไม่ใช้ระยะห่างบนจอแปลผลความหมาย เส้นเชื่อมไม่ยืนยันว่าเป็นหลักฐานสนับสนุนทางคลินิก</p>
          </div>
          <div className="grid grid-cols-3 gap-2 text-xs">
            <div className="rounded bg-surface-container-lowest px-3 py-2"><span className="block font-bold text-on-surface">{nodes.length}</span><span className="text-on-surface-variant">nodes</span></div>
            <div className="rounded bg-surface-container-lowest px-3 py-2"><span className="block font-bold text-on-surface">{edges.length}</span><span className="text-on-surface-variant">links</span></div>
            <div className="rounded bg-surface-container-lowest px-3 py-2"><span className="block font-bold text-on-surface">{formatNumber(averageDistance, 2)}</span><span className="text-on-surface-variant">avg d</span></div>
          </div>
        </div>
      </div>
      <div className="p-5">
        <div className="mb-4 flex flex-wrap gap-2 text-xs">
          <button aria-pressed={showZones} className={`min-h-11 rounded-lg px-3 py-2 font-semibold ${showZones ? 'bg-teal-600 text-white' : 'bg-surface-container-high text-on-surface'}`} onClick={() => setShowZones((value) => !value)} type="button">กลุ่มประเภทข้อมูล</button>
          <button aria-pressed={showLinks} className={`min-h-11 rounded-lg px-3 py-2 font-semibold ${showLinks ? 'bg-teal-600 text-white' : 'bg-surface-container-high text-on-surface'}`} onClick={() => setShowLinks((value) => !value)} type="button">Semantic Links</button>
          <button aria-pressed={showSignal} className={`min-h-11 rounded-lg px-3 py-2 font-semibold ${showSignal ? 'bg-teal-600 text-white' : 'bg-surface-container-high text-on-surface'}`} onClick={() => setShowSignal((value) => !value)} type="button">Live Signal</button>
          <button aria-pressed={showLabels} className={`min-h-11 rounded-lg px-3 py-2 font-semibold ${showLabels ? 'bg-teal-600 text-white' : 'bg-surface-container-high text-on-surface'}`} onClick={() => setShowLabels((value) => !value)} type="button">Labels</button>
          <button aria-pressed={layoutMode === 'result'} className={`min-h-11 rounded-lg px-3 py-2 font-semibold ${layoutMode === 'result' ? 'bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-950' : 'bg-surface-container-high text-on-surface'}`} onClick={() => applyLayoutMode('result')} type="button">Layout: Result</button>
          <button aria-pressed={layoutMode === 'category'} className={`min-h-11 rounded-lg px-3 py-2 font-semibold ${layoutMode === 'category' ? 'bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-950' : 'bg-surface-container-high text-on-surface'}`} onClick={() => applyLayoutMode('category')} type="button">Layout: Category</button>
          <button className="min-h-11 rounded-lg bg-surface-container-high px-3 py-2 font-semibold text-on-surface transition-colors hover:bg-surface-container-highest" onClick={resetManualLayout} type="button">Reset Layout</button>
        </div>
        <p className="mb-3 text-xs font-semibold text-on-surface-variant">
          ลาก query/problem/evidence node เพื่อจัดตำแหน่งใหม่ได้ เมื่อ node ทับเส้นหรือข้อมูลสำคัญ
          {draggedCount ? ` ตอนนี้มี ${draggedCount} node ที่ถูกย้ายจากตำแหน่งมาตรฐาน` : ' ตอนนี้แผนที่ยังอยู่ในตำแหน่งมาตรฐาน'}
        </p>
        <svg
          className={`semantic-map h-[680px] w-full select-none overflow-hidden rounded-xl border border-outline-variant/25 bg-surface-container-low ${dragNodeId ? 'cursor-grabbing' : ''}`}
          data-testid="vector-space-scene"
          onPointerLeave={() => setDragNodeId(null)}
          onPointerMove={handleMapPointerMove}
          onPointerUp={() => setDragNodeId(null)}
          viewBox={`0 0 ${SEMANTIC_MAP_WIDTH} ${SEMANTIC_MAP_HEIGHT}`}
        >
          <defs>
            <marker id="semantic-arrow-teal" markerHeight="6" markerWidth="6" orient="auto" refX="5" refY="3"><polygon fill="#14b8a6" points="0 0, 6 3, 0 6" /></marker>
            <marker id="semantic-arrow-sky" markerHeight="6" markerWidth="6" orient="auto" refX="5" refY="3"><polygon fill="#38bdf8" points="0 0, 6 3, 0 6" /></marker>
            <marker id="semantic-arrow-violet" markerHeight="6" markerWidth="6" orient="auto" refX="5" refY="3"><polygon fill="#a78bfa" points="0 0, 6 3, 0 6" /></marker>
          </defs>
          {showZones && (
            <g opacity="0.95">
              <rect fill="#ccfbf1" height="540" opacity="0.14" rx="8" width="282" x="318" y="70" />
              <rect fill="#e0f2fe" height="540" opacity="0.16" rx="8" width="276" x="708" y="70" />
              <rect fill="none" height="540" rx="8" stroke="#14b8a6" strokeDasharray="7 8" strokeOpacity="0.28" width="282" x="318" y="70" />
              <rect fill="none" height="540" rx="8" stroke="#38bdf8" strokeDasharray="7 8" strokeOpacity="0.28" width="276" x="708" y="70" />
              <text fill="#0f766e" fontSize="12" fontWeight="700" x="54" y="58">query</text>
              <text fill="#0f766e" fontSize="12" fontWeight="700" x="402" y="58">problems</text>
              <text fill="#0369a1" fontSize="12" fontWeight="700" x="772" y="58">retrieved docs</text>
            </g>
          )}
          {visibleEdges.map((edge, index) => {
            const source = byId[edge.source];
            const target = byId[edge.target];
            const path = edgePath(source, target);
            const isActive = activeEdges.includes(edge);
            const markerId = edge.edge_type === 'query-document' ? 'url(#semantic-arrow-sky)' : edge.edge_type === 'problem-document' ? 'url(#semantic-arrow-violet)' : 'url(#semantic-arrow-teal)';
            return (
              <g key={`${edge.source}-${edge.target}-${edge.edge_type}`}>
                <path className={showSignal && isActive ? 'semantic-edge semantic-edge-active' : 'semantic-edge'} d={path} fill="none" markerEnd={markerId} stroke={edgeColor(edge)} strokeOpacity={isActive ? 0.85 : 0.28} strokeWidth={isActive ? 2.6 : 1.5} />
                {showSignal && isActive && (
                  <circle className="semantic-packet" fill={edgeColor(edge)} r="4">
                    <animateMotion begin={`${index * 0.18}s`} dur="2.2s" path={path} repeatCount="indefinite" />
                  </circle>
                )}
              </g>
            );
          })}
          {positionedNodes.map((node) => {
            const tone = nodeTone(node);
            const isActive = node.id === activeNode?.id;
            const distance = recordedNumber(node.semantic_distance_to_query);
            return (
              <g
                aria-label={`${node.id} ${node.label || node.type || ''} score ${formatNumber(node.score, 2)}`}
                className="semantic-node"
                data-vector-node={node.id}
                key={node.id}
                onClick={() => handleNodeFocus(node)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    handleNodeFocus(node, 'keyboard');
                  }
                }}
                onPointerDown={(event) => handleNodeDragStart(event, node)}
                onPointerEnter={() => !dragNodeId && handleNodeFocus(node, 'hover')}
                role="button"
                tabIndex="0"
              >
                <rect fill={tone.fill} height={node.height} rx="8" stroke={tone.stroke} strokeOpacity={isActive ? 1 : 0.55} strokeWidth={isActive ? 2.5 : 1.4} width={node.width} x={node.px - node.width / 2} y={node.py - node.height / 2} />
                <text fill={tone.text} fontSize="13" fontWeight="800" x={node.px - node.width / 2 + 12} y={node.py - 12}>{node.id}</text>
                {showLabels && (
                  <text fill={tone.text} fontSize="10" fontWeight="600" x={node.px - node.width / 2 + 12} y={node.py + 7}>
                    {(node.label || node.type || '').slice(0, 34)}
                  </text>
                )}
                <text fill={tone.text} fontSize="9" fontWeight="700" opacity="0.72" x={node.px - node.width / 2 + 12} y={node.py + 24}>{node.type === 'query' ? 'case query' : `d=${formatNumber(distance, 2)} score=${formatNumber(node.score, 2)}`}</text>
                {isActive && <rect fill="none" height={node.height + 10} rx="10" stroke="#14b8a6" strokeDasharray="4 4" strokeWidth="1.5" width={node.width + 10} x={node.px - node.width / 2 - 5} y={node.py - node.height / 2 - 5} />}
              </g>
            );
          })}
        </svg>
        <div className="mt-4 grid gap-3 lg:grid-cols-[0.9fr_1.2fr]">
          <div className="semantic-detail-panel max-h-[260px] overflow-y-auto rounded-xl bg-surface-container-low p-4">
            <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Selected Node</div>
            <h4 className="mt-1 flex items-center gap-2 font-headline text-lg font-bold text-on-surface">
              {prettyNodeId(activeNode?.id) || (selectionOutsideProjection ? prettyNodeId(selectedNodeId) : 'N/A')}
              {activeNode && <span className="rounded bg-surface-container-high px-2 py-0.5 text-[10px] font-bold uppercase text-on-surface-variant">{nodeTypeLabel(activeNode.type)}</span>}
            </h4>
            <p className="mt-2 text-sm font-semibold leading-relaxed text-on-surface">{nodeTitle}</p>
            <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">{interactionNote}</p>
            <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
              <span className="rounded bg-surface-container-lowest p-2">score <strong>{formatNumber(activeScore, 3)}</strong></span>
              <span className="rounded bg-surface-container-lowest p-2">distance <strong>{formatNumber(activeNode?.semantic_distance_to_query, 3)}</strong></span>
              <span className="rounded bg-surface-container-lowest p-2">น้ำหนัก taxonomy <strong>{taxonomyWeight(activeNode || {}) ?? '—'}</strong></span>
              <span className="rounded bg-surface-container-lowest p-2">links <strong>{activeNode ? activeEdges.length : '—'}</strong></span>
            </div>
          </div>
          <div className="semantic-detail-panel max-h-[360px] overflow-y-auto rounded-xl bg-surface-container-low p-4">
            <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Interpretation</div>
            <p className="mt-2 border-l-2 border-teal-500 bg-surface-container-lowest px-3 py-2 text-sm leading-relaxed text-on-surface-variant">
              <strong className="text-on-surface">{prettyNodeId(activeNode?.id)}</strong>: {selectionOutsideProjection ? 'ไม่มีระยะ semantic ของรายการที่เลือกใน projection นี้ ระบบแสดงเฉพาะค่าที่คำนวณและบันทึกจริง' : vectorInterpretation(activeNode, queryNode, activeEdge)}
            </p>
            {activeNode?.type === 'document' && (
              <div className="mt-3 space-y-3">
                <div className="grid gap-2 sm:grid-cols-3">
                  <div className="rounded-lg bg-surface-container-lowest p-3">
                    <div className="text-[10px] font-bold uppercase tracking-widest text-sky-700 dark:text-sky-300">Document</div>
                    <div className="mt-1 text-sm font-bold text-on-surface">Rank {activeDoc?.rank ?? activeNode.rank ?? 'N/A'}</div>
                    <div className="mt-1 text-xs text-on-surface-variant">{activeDoc?.source || activeNode.source || 'ไม่พบ source'}</div>
                  </div>
                  <div className="rounded-lg bg-surface-container-lowest p-3">
                    <div className="text-[10px] font-bold uppercase tracking-widest text-teal-700 dark:text-teal-300">Retrieval</div>
                    <div className="mt-1 text-sm font-bold text-on-surface">H2L {formatNumber(activeDoc?.h2l_final_score ?? activeNode.score, 3)}</div>
                    <div className="mt-1 text-xs text-on-surface-variant">base {formatNumber(activeDoc?.base_score, 3)} · rerank {formatNumber(activeDoc?.rerank_score, 3)}</div>
                  </div>
                  <div className="rounded-lg bg-surface-container-lowest p-3">
                    <div className="text-[10px] font-bold uppercase tracking-widest text-violet-700 dark:text-violet-300">Semantic</div>
                    <div className="mt-1 text-sm font-bold text-on-surface">d={formatNumber(activeNode?.semantic_distance_to_query, 3)}</div>
                    <div className="mt-1 text-xs text-on-surface-variant">ยิ่งต่ำยิ่งใกล้เคส</div>
                  </div>
                </div>
                <section className="rounded-lg bg-surface-container-lowest p-3">
                  <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Supported Problems</div>
                  {(activeDoc?.matched_problem_evidence || []).length ? (
                    <div className="mt-2 flex flex-wrap gap-2">
                      {activeDoc.matched_problem_evidence.map((item) => (
                        <span className="rounded bg-teal-50 px-2 py-1 text-xs font-bold text-teal-800 dark:bg-teal-950/40 dark:text-teal-100" key={`${activeDoc.id}-${item.code}`}>
                          {item.code} · {(item.matched_keywords || item.matched_name_terms || []).slice(0, 3).join(', ') || item.name}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">ยังไม่พบ keyword evidence ที่ผูกกับ problem code โดยตรง ต้องอ่านเนื้อหาเอกสารร่วมกับ score</p>
                  )}
                </section>
                <section className="rounded-lg bg-surface-container-lowest p-3">
                  <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Document Text</div>
                  <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-on-surface-variant">{detailText || 'ไม่มีข้อความเอกสารให้แสดง'}</p>
                </section>
              </div>
            )}
            {activeNode?.type === 'problem' && (
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <div className="rounded-lg bg-surface-container-lowest p-3">
                  <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Detector Evidence</div>
                  <p className="mt-2 text-sm leading-relaxed text-on-surface-variant">{activeProblem?.reasoning || activeNode.explanation || 'ไม่มีคำอธิบายเพิ่มเติม'}</p>
                </div>
                <div className="rounded-lg bg-surface-container-lowest p-3">
                  <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Matched Keywords</div>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {(activeProblem?.matched_keywords || []).length
                      ? activeProblem.matched_keywords.map((keyword) => <span className="rounded bg-teal-50 px-2 py-1 text-xs font-bold text-teal-800 dark:bg-teal-950/40 dark:text-teal-100" key={keyword}>{keyword}</span>)
                      : <span className="text-xs text-on-surface-variant">ไม่พบ keyword ที่ส่งมาจาก detector</span>}
                  </div>
                </div>
              </div>
            )}
            {activeNode?.type === 'query' && (
              <section className="mt-3 rounded-lg bg-surface-container-lowest p-3">
                <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Case Text</div>
                <p className="mt-2 text-sm leading-relaxed text-on-surface-variant">{activeNode.raw_text || activeNode.label}</p>
              </section>
            )}
            {!!linkedNodes.length && (
              <div className="mt-3 rounded-lg bg-surface-container-lowest p-3">
                <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Linked Nodes</div>
                <div className="mt-2 flex flex-wrap gap-2">
                  {linkedNodes.map((node) => <span className="rounded bg-surface-container-high px-2 py-1 text-xs font-bold text-on-surface" key={node.id}>{prettyNodeId(node.id)} · {nodeTypeLabel(node.type)}</span>)}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function VectorTab({ displayResult }) {
  const vector = displayResult.vector_space || {};
  const nodes = vector.nodes || [];
  const edges = vector.edges || [];
  const listNodes = useMemo(() => buildEvidenceNodeList(displayResult), [displayResult]);
  const [selectedNodeId, setSelectedNodeId] = useState('');
  const [nodeListSortMode, setNodeListSortMode] = useState('result');
  const [nodeGroupState, setNodeGroupState] = useState({ scope: '', groups: {} });
  const sortedNodeList = [...listNodes].sort((a, b) => {
    const typeOrder = { query: 0, problem: 1, document: 2 };
    const aType = typeOrder[a.type] ?? 9;
    const bType = typeOrder[b.type] ?? 9;
    if (aType !== bType) return aType - bType;

    if (a.type === 'problem' && b.type === 'problem') {
      if (nodeListSortMode === 'category') {
        return problemCodeGroup(a.code || a.id).localeCompare(problemCodeGroup(b.code || b.id), undefined, { numeric: true })
          || String(a.code || a.id).localeCompare(String(b.code || b.id), undefined, { numeric: true })
          || Number(b.score || 0) - Number(a.score || 0);
      }
      return Number(b.score || 0) - Number(a.score || 0)
        || String(a.code || a.id).localeCompare(String(b.code || b.id), undefined, { numeric: true });
    }

    if (a.type === 'document' && b.type === 'document') {
      const aDoc = evidenceDocument(a, displayResult.retrieved_docs || []);
      const bDoc = evidenceDocument(b, displayResult.retrieved_docs || []);
      if (nodeListSortMode === 'category') {
        const aGroup = problemCodeGroup(aDoc?.matched_problem_evidence?.[0]?.code);
        const bGroup = problemCodeGroup(bDoc?.matched_problem_evidence?.[0]?.code);
        return aGroup.localeCompare(bGroup, undefined, { numeric: true })
          || Number(aDoc?.rank || a.rank || 999) - Number(bDoc?.rank || b.rank || 999);
      }
      return Number(aDoc?.rank || a.rank || 999) - Number(bDoc?.rank || b.rank || 999)
        || Number(b.score || 0) - Number(a.score || 0);
    }

    return String(a.id).localeCompare(String(b.id), undefined, { numeric: true });
  });
  const vectorCaseKey = `${displayResult.case_id || 'no-case'}::${displayResult.case_description || ''}::${listNodes.length}`;
  const nodeGroups = useMemo(() => {
    const grouped = new Map();
    sortedNodeList.forEach((node) => {
      let key = 'query';
      let label = 'Case Query';
      if (node.type === 'problem') {
        const group = problemCodeGroup(node.code || node.id);
        key = `problem:${group}`;
        label = `Problem Group ${problemCodeGroupLabel(group)}`;
      } else if (node.type === 'document') {
        const doc = evidenceDocument(node, displayResult.retrieved_docs || []);
        const group = problemCodeGroup(doc?.matched_problem_evidence?.[0]?.code);
        key = `document:${group}`;
        label = `Evidence Group ${problemCodeGroupLabel(group)}`;
      }
      if (!grouped.has(key)) grouped.set(key, { key, label, items: [] });
      grouped.get(key).items.push(node);
    });
    return Array.from(grouped.values());
  }, [displayResult.retrieved_docs, sortedNodeList]);
  const activeListNodeId = sortedNodeList.some((node) => node.id === selectedNodeId)
    ? selectedNodeId
    : (sortedNodeList.find((node) => node.type !== 'query')?.id || sortedNodeList[0]?.id || '');
  const activeListNode = sortedNodeList.find((node) => node.id === activeListNodeId);
  const activeListDocument = evidenceDocument(activeListNode, displayResult.retrieved_docs || []);
  const activeListProblem = activeListNode?.type === 'problem'
    ? (displayResult.problems || []).find((problem) => String(problem.code) === String(activeListNode.code))
    : null;
  const nodeGroupScope = `${vectorCaseKey}::${nodeListSortMode}`;
  const collapsedNodeGroups = nodeGroupState.scope === nodeGroupScope ? nodeGroupState.groups : {};

  const toggleNodeGroup = (groupKey) => {
    setNodeGroupState((current) => {
      const groups = current.scope === nodeGroupScope ? current.groups : {};
      return { scope: nodeGroupScope, groups: { ...groups, [groupKey]: !groups[groupKey] } };
    });
  };

  const setAllNodeGroups = (collapsed) => {
    const next = {};
    nodeGroups.forEach(({ key }) => {
      next[key] = collapsed;
    });
    setNodeGroupState({ scope: nodeGroupScope, groups: next });
  };

  const renderNodeButton = (node) => {
    const isActive = node.id === activeListNodeId;
    const doc = evidenceDocument(node, displayResult.retrieved_docs || []);
    return (
      <button
        aria-pressed={isActive}
        className={`w-full min-w-0 rounded border p-3 text-left text-sm transition-all ${isActive ? 'border-teal-500 bg-teal-50 text-teal-950 ring-2 ring-teal-600/15 dark:bg-teal-950/40 dark:text-teal-100' : 'border-transparent bg-surface-container-low text-on-surface hover:border-teal-500/30 hover:bg-surface-container'}`}
        data-evidence-node-id={node.id}
        key={node.id}
        onClick={() => setSelectedNodeId(node.id)}
        type="button"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex min-w-0 flex-wrap items-center gap-2">
            <span className="max-w-full shrink-0 break-all font-bold text-on-surface">{prettyNodeId(node.id)}</span>
            {node.type !== 'query' && (
              <span className="rounded bg-surface-container-high px-2 py-0.5 text-[10px] font-bold uppercase text-on-surface-variant">
                {node.type === 'document' ? `group ${problemCodeGroup(doc?.matched_problem_evidence?.[0]?.code)}` : `group ${problemCodeGroup(node.code || node.id)}`}
              </span>
            )}
          </div>
          <StatusBadge label={nodeTypeLabel(node.type)} tone={node.type === 'query' ? 'neutral' : 'live'} />
        </div>
        <p className="mt-1 break-words text-xs leading-relaxed text-on-surface-variant">{doc?.title || node.label}</p>
        {node.type !== 'query' && <p className="mt-1 text-xs text-on-surface">{node.type === 'problem' ? 'คะแนน detector' : 'คะแนน retrieval'} {formatNumber(node.score, 3)} · semantic distance {formatNumber(node.semantic_distance_to_query, 3)}</p>}
        {isActive && node.type === 'document' && (
          <div className="mt-3 rounded-lg bg-surface-container-lowest p-3 text-xs leading-relaxed text-on-surface-variant">
            <div className="font-bold text-on-surface">Doc {doc?.rank ?? node.rank ?? prettyNodeId(node.id)} · {doc?.source || node.source || 'source N/A'}</div>
            <p className="mt-1">{compactText(doc?.snippet || node.raw_text, 180) || 'ไม่มี preview'}</p>
            <div className="mt-2 flex flex-wrap gap-2">
              <span className="rounded bg-surface-container-high px-2 py-1 font-bold text-on-surface">score {formatNumber(doc?.h2l_final_score ?? node.score, 3)}</span>
              <span className="rounded bg-surface-container-high px-2 py-1 font-bold text-on-surface">support {(doc?.matched_problem_evidence || []).length}</span>
            </div>
          </div>
        )}
      </button>
    );
  };

  return (
    <section className="rounded-xl bg-surface-container-low p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-headline text-lg font-bold">Semantic Evidence Map</h2>
          <p className="mt-1 text-sm text-on-surface-variant">{vector.note || 'Projection appears after runtime retrieval.'}</p>
          <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">แผนที่แสดงค่าความคล้ายจาก embedding และเส้นเชื่อมที่ runtime บันทึก ส่วน Matrix แสดงจำนวนคำที่จับคู่กับเอกสาร ทั้งสองมุมมองยังต้องอ่านเนื้อหาเพื่อยืนยันความเกี่ยวข้อง</p>
        </div>
        <StatusBadge label={vector.projection || 'not-generated'} tone={vector.embedding_status === 'ready' ? 'live' : vector.embedding_status === 'error' ? 'error' : 'warning'} />
      </div>
      <div className="mt-6 grid grid-cols-12 gap-6">
        <div className="col-span-12">
          {nodes.length ? <VectorScene edges={edges} nodes={nodes} onSelectNode={setSelectedNodeId} problems={displayResult.problems || []} retrievedDocs={displayResult.retrieved_docs || []} selectedNodeId={activeListNodeId} /> : (
            <div className="rounded-xl bg-surface-container-lowest p-8 text-sm text-on-surface-variant">ยังไม่มี semantic map จาก embedding จริง ตรวจ runtime status ของ embedding_model/vector_index แล้วรันวิเคราะห์ใหม่</div>
          )}
        </div>
        <div className="col-span-12 grid gap-4 lg:grid-cols-[320px_minmax(0,1fr)]">
          <div className="space-y-4">
            <div className="rounded-xl bg-surface-container-lowest p-5">
            <h3 className="font-headline text-lg font-bold">How to Read This Map</h3>
            <div className="mt-3 space-y-3 text-sm leading-relaxed text-on-surface-variant">
              <p><strong className="text-on-surface">query:</strong> เคสจริงที่กำลังวิเคราะห์ เป็นจุดเริ่มต้นทางซ้ายของแผนที่</p>
              <p><strong className="text-on-surface">problems:</strong> ประเด็นที่ detector พบจากข้อความ คะแนนแสดงการจับคู่ของระบบ ไม่ใช่ความมั่นใจในการวินิจฉัยหรือผลประเมินทางคลินิก</p>
              <p><strong className="text-on-surface">supporting docs:</strong> เอกสารที่ดึงมาเพื่อช่วยอธิบายหรือรองรับ problem นั้น ๆ ไม่ใช่คำตอบสุดท้าย แต่เป็นหลักฐานประกอบ</p>
              <p><strong className="text-on-surface">distance:</strong> 1 − cosine similarity ในโมเดล embedding นี้ ค่าต่ำหมายถึงคล้ายกันมากในโมเดล ไม่ใช่ระยะห่างบนจอหรือความถูกต้องทางคลินิก</p>
              <p><strong className="text-on-surface">score:</strong> อ่านค่าตัวเลขจากผลจริงของ detector หรือ retrieval/H2L คะแนนของแต่ละวิธีมีมาตราส่วนต่างกัน จึงไม่เปรียบเทียบข้ามชนิดและไม่ใช้เป็นความน่าจะเป็นทางคลินิก</p>
              <p><strong className="text-on-surface">live signal:</strong> จุดวิ่งบนเส้นช่วยบอก path ที่กำลังเลือกอ่าน ไม่ได้เป็นคะแนนใหม่</p>
            </div>
            <div className="mt-4 rounded-lg bg-surface-container-low p-3 text-xs leading-relaxed text-on-surface">
              เลือกประเด็นหรือเอกสาร แล้วอ่านข้อความที่ระบบค้นคืนเพื่อยืนยันความเกี่ยวข้อง เส้นเชื่อมและคะแนน retrieval ยังไม่ยืนยันว่าประเด็นนั้นถูกต้องทางคลินิก
            </div>
            </div>
            <div className="rounded-xl bg-surface-container-lowest p-5">
              <h3 className="font-headline font-bold">Legend</h3>
              <div className="mt-3 space-y-2 text-sm">
                {(vector.legend || [
                  { edge_type: 'query-problem', label: 'ข้อความเคส ↔ รหัสปัญหา' },
                  { edge_type: 'query-document', label: 'ข้อความเคส ↔ เอกสารหลักฐาน' },
                  { edge_type: 'problem-document', label: 'รหัสปัญหา ↔ เอกสารหลักฐาน' },
                ]).map((item) => (
                  <div key={item.edge_type} className="flex items-center gap-2 text-on-surface-variant">
                    <span className={`h-2 w-8 rounded ${item.edge_type === 'query-document' ? 'bg-sky-400' : item.edge_type === 'problem-document' ? 'bg-violet-400' : 'bg-teal-300'}`} />
                    {item.label}
                  </div>
                ))}
              </div>
            </div>
          </div>
          <div className="min-w-0 rounded-xl bg-surface-container-lowest p-5" data-evidence-node-list>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="font-headline font-bold">Node List</h3>
                <p className="mt-1 text-xs text-on-surface-variant">{listNodes.length} รายการจากข้อความเคส ผล detector และเอกสารที่ค้นคืนจริง เรียงตามผลลัพธ์หรือกลุ่มรหัสได้</p>
                <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">รายการแสดงได้แม้ embedding ยังไม่พร้อม ค่า semantic distance ที่ไม่มีการคำนวณแสดง — โดยไม่สร้างค่าขึ้นเอง</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge label={activeListNodeId || 'none'} tone={activeListNodeId ? 'live' : 'neutral'} />
                <button
                  aria-pressed={nodeListSortMode === 'result'}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold transition-colors ${nodeListSortMode === 'result' ? 'bg-teal-600 text-white' : 'bg-surface-container-low text-on-surface hover:bg-surface-container'}`}
                  onClick={() => setNodeListSortMode('result')}
                  type="button"
                >
                  ตามผลลัพธ์
                </button>
                <button
                  aria-pressed={nodeListSortMode === 'category'}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold transition-colors ${nodeListSortMode === 'category' ? 'bg-teal-600 text-white' : 'bg-surface-container-low text-on-surface hover:bg-surface-container'}`}
                  onClick={() => setNodeListSortMode('category')}
                  type="button"
                >
                  ตามกลุ่มรหัส
                </button>
                {nodeListSortMode === 'category' && nodeGroups.length > 1 && (
                  <>
                    <button
                      className="rounded-lg bg-surface-container-low px-3 py-1.5 text-xs font-bold text-on-surface transition-colors hover:bg-surface-container"
                      onClick={() => setAllNodeGroups(false)}
                      type="button"
                    >
                      ขยายทั้งหมด
                    </button>
                    <button
                      className="rounded-lg bg-surface-container-low px-3 py-1.5 text-xs font-bold text-on-surface transition-colors hover:bg-surface-container"
                      onClick={() => setAllNodeGroups(true)}
                      type="button"
                    >
                      ย่อทั้งหมด
                    </button>
                  </>
                )}
              </div>
            </div>
            {!listNodes.length ? (
              <p className="mt-4 rounded-lg bg-surface-container-low p-4 text-sm text-on-surface-variant" role="status">ยังไม่มีรายการจากการวิเคราะห์ กรุณารันวิเคราะห์เคสก่อน หากวิเคราะห์แล้วไม่พบประเด็นหรือเอกสาร รายการจะแสดงเฉพาะข้อความเคส</p>
            ) : nodeListSortMode === 'category' ? (
              <div className="mt-3 space-y-3">
                {nodeGroups.map((group) => {
                  const isCollapsed = collapsedNodeGroups[group.key];
                  return (
                    <section key={group.key} className="rounded-xl bg-surface-container-low p-3">
                      <button
                        aria-expanded={!isCollapsed}
                        className="flex w-full items-center justify-between gap-3 text-left"
                        onClick={() => toggleNodeGroup(group.key)}
                        type="button"
                      >
                        <div>
                          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Node Group</div>
                          <h4 className="mt-1 font-headline text-sm font-bold text-on-surface">{group.label}</h4>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="rounded-lg bg-surface-container-lowest px-2.5 py-1 text-[11px] font-bold text-on-surface">{group.items.length} nodes</span>
                          <span aria-hidden="true" className="material-symbols-outlined text-on-surface-variant">{isCollapsed ? 'expand_more' : 'expand_less'}</span>
                        </div>
                      </button>
                      {!isCollapsed && <div className="mt-3 space-y-2">{group.items.map(renderNodeButton)}</div>}
                    </section>
                  );
                })}
              </div>
            ) : (
              <div className="mt-3 space-y-2">
                {sortedNodeList.map(renderNodeButton)}
              </div>
            )}
            {activeListNode && (
              <section aria-label="รายละเอียดรายการที่เลือก" className="mt-4 rounded-xl border border-outline-variant bg-surface-container-low p-4" data-evidence-node-detail>
                <h4 className="break-words font-headline font-bold text-on-surface">{activeListNode.label || prettyNodeId(activeListNode.id)}</h4>
                {activeListNode.type !== 'query' && <p className="mt-2 text-xs text-on-surface-variant">{activeListNode.type === 'problem' ? 'คะแนน detector' : 'คะแนน retrieval'} {formatNumber(activeListNode.score, 3)} · semantic distance {formatNumber(activeListNode.semantic_distance_to_query, 3)}</p>}
                {activeListProblem && <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">{codingPresentation(activeListProblem).label} · {codingPresentation(activeListProblem).note}</p>}
                {activeListDocument && <p className="mt-2 break-words text-xs text-on-surface-variant">เอกสารลำดับ {activeListDocument.rank ?? '—'} · {activeListDocument.source || 'ไม่ระบุแหล่งที่มา'}</p>}
                <p className="mt-3 whitespace-pre-wrap break-words text-sm leading-relaxed text-on-surface">{activeListNode.raw_text || activeListNode.explanation || 'ไม่มีข้อความหลักฐานเพิ่มเติมในผลลัพธ์นี้'}</p>
                {!!activeListNode.matched_keywords?.length && <p className="mt-3 break-words text-xs text-on-surface-variant">คำที่ detector จับคู่: {activeListNode.matched_keywords.join(' · ')}</p>}
              </section>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}

function PipelineTab({ displayResult, runtimeStatus }) {
  const flow = displayResult.detection_flow || {};
  const info = displayResult.detection_info || {};
  const steps = flow.steps || [];
  const runtime = displayResult.runtime_status || runtimeStatus || {};
  const hasResult = steps.length > 0;
  const [expandedStep, setExpandedStep] = React.useState(null);
  const [animPhase, setAnimPhase] = React.useState(0);
  const [replayKey, setReplayKey] = React.useState(0);
  const [l1Panel, setL1Panel] = React.useState('accepted');
  const [l1FocusKey, setL1FocusKey] = React.useState(null);

  React.useEffect(() => {
    if (!hasResult) { setAnimPhase(0); return; }
    let phase = 0;
    const interval = setInterval(() => { phase += 1; setAnimPhase(phase); if (phase >= 6) clearInterval(interval); }, 350);
    return () => clearInterval(interval);
  }, [hasResult, steps.length, replayKey]);

  const problems = displayResult.problems || [];
  const filtered = displayResult.filtered_out || [];
  const caseDesc = displayResult.case_description || '';
  const sentenceProfile = displayResult.sentence_profile || {};
  const keywordAnalysis = displayResult.keyword_analysis || {};
  const phaseTimings = flow.phase_timings_ms || displayResult.phase_timings_ms || {};
  const l1Total = (info.l1_count || 0) + (info.filtered_count || 0);
  const filteredCount = info.filtered_count ?? flow.filtered_count ?? 0;
  const ambiguitySummary = info.ambiguity_summary || flow.ambiguity_summary || {};
  const reviewLoadCount = Number(
    ambiguitySummary.count ??
    ambiguitySummary.review_count ??
    Object.keys(info.conflicts || {}).length,
  ) || 0;
  const reviewLoadLevel = ambiguitySummary.level || (reviewLoadCount ? 'medium' : 'low');
  const reviewLoadToneClass = reviewLoadLevel === 'high'
    ? 'text-red-700 dark:text-red-300'
    : reviewLoadLevel === 'medium'
      ? 'text-yellow-700 dark:text-yellow-300'
      : 'text-teal-700 dark:text-teal-300';
  const reviewLoadTone = reviewLoadLevel === 'high' || reviewLoadLevel === 'medium' ? 'warning' : 'teal';
  const reviewLoadHint = ambiguitySummary.interpretation
    || (reviewLoadCount ? `${reviewLoadCount} candidate ต้องทบทวนเพิ่ม` : 'ไม่พบสัญญาณกำกวมที่ต้องทบทวนเพิ่ม');
  const retrievedDocsCount = displayResult.retrieved_docs_count ?? 0;
  const totalRuntimeMs = phaseTimings.total ?? ((displayResult.execution_time || 0) * 1000);
  const retrievalMs = phaseTimings.retrieval ?? 0;
  const formatProblemLabel = (problem) => `[${problem.code}] ${problem.name || problem.category || 'ไม่ระบุชื่อปัญหา'}`;
  const acceptedKeywordRows = [...(keywordAnalysis.rows || [])].sort((a, b) => Number(b.confidence || 0) - Number(a.confidence || 0));
  const filteredKeywordRows = [...(keywordAnalysis.filtered_out || filtered || [])].sort((a, b) => Number(b.confidence || 0) - Number(a.confidence || 0));
  const rawL2Status = steps[2]?.status || (info.l2_applied ? 'complete' : info.l2_requested ? 'not-run' : 'skipped');
  const l2NotTriggered = rawL2Status === 'not-run' && info.l2_requested;
  const keywordPool = (() => {
    const counts = new Map();
    [...acceptedKeywordRows, ...filteredKeywordRows].forEach((item) => {
      const keywords = item.keywords || item.matched_keywords || [];
      keywords.forEach((keyword) => {
        if (!keyword) return;
        counts.set(keyword, (counts.get(keyword) || 0) + 1);
      });
    });
    return Array.from(counts.entries())
      .map(([keyword, count]) => ({ keyword, count }))
      .sort((a, b) => b.count - a.count || b.keyword.length - a.keyword.length);
  })();

  const pipeSteps = hasResult ? [
    {
      key: 'case-input',
      icon: 'inbox',
      eyebrow: 'ingest',
      label: 'Case Input',
      count: 1,
      status: 'complete',
      tone: 'teal',
      durationMs: phaseTimings.case_input ?? steps[0]?.duration_ms ?? 0,
      detail: 'รับข้อความเคสจริงเข้าสู่ runtime และเตรียมข้อมูลก่อนเริ่ม detector',
      sub: `"${compactText(caseDesc, 140)}"`,
    },
    {
      key: 'l1',
      icon: 'manage_search',
      eyebrow: 'detect',
      label: 'L1 Keyword Detection',
      count: l1Total,
      status: 'complete',
      tone: 'sky',
      durationMs: phaseTimings.l1 ?? steps[1]?.duration_ms ?? 0,
      detail: `Keyword matching จับ candidate ได้ ${l1Total} รายการ และแยก accepted/filtered จาก evidence เชิงคำ`,
      sub: problems.map(formatProblemLabel).join(', ') || 'ยังไม่มี accepted candidate',
    },
    {
      key: 'l2',
      icon: rawL2Status === 'complete' ? 'auto_awesome' : rawL2Status === 'not-run' ? 'pause_circle' : 'skip_next',
      eyebrow: rawL2Status === 'complete' ? 'validate' : l2NotTriggered ? 'idle' : 'baseline',
      label: rawL2Status === 'complete' ? 'L2 Semantic Validation' : l2NotTriggered ? 'L2 Not Triggered' : 'L2 Skipped (Baseline)',
      count: info.l2_applied ? info.l2_count || 0 : 'skip',
      status: rawL2Status === 'complete' ? 'complete' : 'skipped',
      tone: rawL2Status === 'complete' ? 'violet' : 'slate',
      durationMs: phaseTimings.l2 ?? steps[2]?.duration_ms ?? 0,
      detail: rawL2Status === 'complete'
        ? `Semantic/context gate ตรวจต่อจาก L1 และคัดออก ${filteredCount} รายการ`
        : l2NotTriggered
          ? 'รอบนี้ไม่พบ conflict หรือ candidate ที่ต้อง escalate ไปยัง L2 จึงจบที่ L1'
          : 'Baseline mode จงใจไม่ใช้ L2 semantic validation',
      sub: filtered.length ? `Filtered: ${filtered.map(formatProblemLabel).join(', ')}` : l2NotTriggered ? 'ไม่มีรายการที่ต้องส่งต่อให้ L2 ตรวจเพิ่ม' : 'ไม่มีรายการที่ถูกคัดออก',
    },
    {
      key: 'final',
      icon: 'verified',
      eyebrow: 'output',
      label: 'Final Problems',
      count: problems.length,
      status: 'complete',
      tone: 'emerald',
      durationMs: phaseTimings.finalize ?? steps[3]?.duration_ms ?? 0,
      detail: `สรุป problem codes สุดท้าย ${problems.length} รายการ พร้อมส่งต่อไปยัง retrieval และ visualization`,
      sub: problems.map(formatProblemLabel).join(', ') || 'ไม่พบปัญหา',
    },
  ] : [
    { key: 'case-input', icon: 'inbox', eyebrow: 'ingest', label: 'Case Input', count: '—', status: 'waiting', tone: 'teal', durationMs: 0 },
    { key: 'l1', icon: 'manage_search', eyebrow: 'detect', label: 'L1 Keyword Detection', count: '—', status: 'waiting', tone: 'sky', durationMs: 0 },
    { key: 'l2', icon: 'auto_awesome', eyebrow: 'validate', label: 'L2 Semantic Validation', count: '—', status: 'waiting', tone: 'violet', durationMs: 0 },
    { key: 'final', icon: 'verified', eyebrow: 'output', label: 'Final Problems', count: '—', status: 'waiting', tone: 'emerald', durationMs: 0 },
  ];
  const activeStageCount = hasResult ? Math.min(pipeSteps.length, animPhase) : 0;
  const pipelineProgress = hasResult ? Math.max(0, Math.min(100, ((activeStageCount - 1) / Math.max(1, pipeSteps.length - 1)) * 100)) : 0;
  const selectedStepIndex = expandedStep !== null ? expandedStep : Math.max(0, activeStageCount - 1);
  const selectedStep = pipeSteps[selectedStepIndex];
  const l2Retention = l1Total ? Math.max(0, Math.min(1, (l1Total - filteredCount) / l1Total)) : 0;
  const stageTone = {
    teal: {
      icon: 'bg-teal-600 text-white',
      text: 'text-teal-700 dark:text-teal-300',
      soft: 'bg-teal-50 dark:bg-teal-950/40',
      border: 'border-teal-500/40',
      glow: 'shadow-[0_18px_45px_-28px_rgba(13,148,136,0.75)]',
      rail: 'bg-teal-500',
    },
    sky: {
      icon: 'bg-sky-500 text-white',
      text: 'text-sky-700 dark:text-sky-300',
      soft: 'bg-sky-50 dark:bg-sky-950/40',
      border: 'border-sky-400/50',
      glow: 'shadow-[0_18px_45px_-28px_rgba(14,165,233,0.75)]',
      rail: 'bg-sky-400',
    },
    violet: {
      icon: 'bg-violet-500 text-white',
      text: 'text-violet-700 dark:text-violet-300',
      soft: 'bg-violet-50 dark:bg-violet-950/40',
      border: 'border-violet-400/50',
      glow: 'shadow-[0_18px_45px_-28px_rgba(139,92,246,0.75)]',
      rail: 'bg-violet-400',
    },
    slate: {
      icon: 'bg-surface-container-highest text-on-surface-variant',
      text: 'text-on-surface-variant',
      soft: 'bg-surface-container-low',
      border: 'border-outline-variant/40',
      glow: '',
      rail: 'bg-surface-container-highest',
    },
    emerald: {
      icon: 'bg-emerald-600 text-white',
      text: 'text-emerald-700 dark:text-emerald-300',
      soft: 'bg-emerald-50 dark:bg-emerald-950/40',
      border: 'border-emerald-500/40',
      glow: 'shadow-[0_18px_45px_-28px_rgba(16,185,129,0.75)]',
      rail: 'bg-emerald-500',
    },
  };
  const selectedTone = stageTone[selectedStep?.tone] || stageTone.slate;

  React.useEffect(() => {
    if (selectedStep?.key !== 'l1') {
      setL1FocusKey(null);
    }
  }, [selectedStep?.key]);

  const selectedStats = [];
  let selectedNarrative = selectedStep?.detail || 'เลือก stage เพื่อดู runtime detail';
  let selectedBody = null;

  if (selectedStep?.key === 'case-input') {
    const actorRoles = sentenceProfile.actor_roles || {};
    selectedStats.push(
      { label: 'Phase Time', value: formatDurationMs(selectedStep.durationMs), tone: 'bg-teal-50 text-teal-700 dark:bg-teal-950/40 dark:text-teal-200' },
      { label: 'Characters', value: `${caseDesc.length}`, tone: 'bg-surface-container-low text-on-surface' },
      { label: 'Negation', value: `${(sentenceProfile.negation_markers || []).length}`, tone: 'bg-surface-container-low text-on-surface' },
      { label: 'Actor Mentions', value: `${(actorRoles.mentions || []).length}`, tone: 'bg-surface-container-low text-on-surface' },
    );
    selectedNarrative = 'ส่วนนี้แสดงข้อความเคสต้นทางและตัวบ่งชี้พื้นฐานที่ใช้ตั้งต้นการวิเคราะห์ เช่น negation, actor mentions และขนาดของข้อความ';
    selectedBody = (
      <>
        <div className="mt-4 rounded-xl bg-surface-container-low p-4">
          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Original Case</div>
          <p className="mt-2 text-sm leading-relaxed text-on-surface">{caseDesc || 'ไม่มีข้อความเคส'}</p>
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl bg-surface-container-low p-4">
            <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Negation Markers</div>
            <div className="mt-2 flex flex-wrap gap-2">
              {(sentenceProfile.negation_markers || []).length
                ? (sentenceProfile.negation_markers || []).map((marker) => (
                  <span className="rounded-lg bg-error-container px-2.5 py-1 text-xs font-bold text-on-error-container" key={marker}>
                    {marker}
                  </span>
                ))
                : <span className="text-xs text-on-surface-variant">ไม่พบ negation marker</span>}
            </div>
          </div>
          <div className="rounded-xl bg-surface-container-low p-4">
            <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Actors + Actions</div>
            <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">
              agent {(sentenceProfile.actor_roles?.agents || []).join(', ') || 'ไม่พบ'} | target {(sentenceProfile.actor_roles?.targets || []).join(', ') || 'ไม่พบ'} | action {(sentenceProfile.actor_roles?.actions || []).join(', ') || 'ไม่พบ'}
            </p>
          </div>
        </div>
      </>
    );
  } else if (selectedStep?.key === 'l1') {
    const l1Items = l1Panel === 'accepted' ? acceptedKeywordRows : filteredKeywordRows;
    selectedStats.push(
      { label: 'Phase Time', value: formatDurationMs(selectedStep.durationMs), tone: 'bg-sky-50 text-sky-700 dark:bg-sky-950/40 dark:text-sky-200' },
      { label: 'Candidates', value: `${l1Total}`, tone: 'bg-surface-container-low text-on-surface' },
      { label: 'Accepted', value: `${acceptedKeywordRows.length}`, tone: 'bg-green-50 text-green-700 dark:bg-green-950/40 dark:text-green-200' },
      { label: 'Filtered', value: `${filteredKeywordRows.length}`, tone: filteredKeywordRows.length ? 'bg-yellow-50 text-yellow-700 dark:bg-yellow-950/40 dark:text-yellow-200' : 'bg-surface-container-low text-on-surface' },
      { label: 'Keyword Pool', value: `${keywordPool.length}`, tone: 'bg-surface-container-low text-on-surface' },
    );
    selectedNarrative = 'L1 เป็นชั้นที่อ่าน evidence เชิงคำโดยตรงจากข้อความเคส คุณกดสลับดู accepted, filtered และ keyword pool ได้เพื่อเช็กว่าระบบจับอะไรจาก lexical signal จริง';
    selectedBody = (
      <>
        <div className="mt-4 flex flex-wrap gap-2">
          {[
            { id: 'accepted', label: `Accepted ${acceptedKeywordRows.length}` },
            { id: 'filtered', label: `Filtered ${filteredKeywordRows.length}` },
            { id: 'keywords', label: `Keyword Pool ${keywordPool.length}` },
          ].map((panel) => (
            <button
              className={`rounded-lg px-3 py-2 text-xs font-bold transition-colors ${l1Panel === panel.id ? 'bg-sky-500 text-white shadow-sm' : 'bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high'}`}
              key={panel.id}
              onClick={() => { setL1Panel(panel.id); setL1FocusKey(null); }}
              type="button"
            >
              {panel.label}
            </button>
          ))}
        </div>

        {l1Panel === 'keywords' ? (
          <div className="mt-4 grid gap-2 sm:grid-cols-2">
            {keywordPool.length ? keywordPool.map((item) => (
              <div className="flex items-center justify-between rounded-xl bg-surface-container-low p-3" key={item.keyword}>
                <span className="text-sm font-semibold text-on-surface">{item.keyword}</span>
                <span className="rounded-lg bg-sky-100 px-2 py-1 text-xs font-bold text-sky-900 dark:bg-sky-950/50 dark:text-sky-100">{item.count} hits</span>
              </div>
            )) : (
              <div className="rounded-xl bg-surface-container-low p-4 text-sm text-on-surface-variant">ยังไม่มี keyword ที่ detector บันทึกไว้</div>
            )}
          </div>
        ) : (
          <div className="mt-4 space-y-3">
            {l1Items.length ? l1Items.slice(0, 8).map((item, index) => {
              const itemKey = `${l1Panel}-${item.code || 'unknown'}-${index}`;
              const isOpen = l1FocusKey === itemKey;
              const keywords = item.keywords || item.matched_keywords || [];
              const reasoning = item.reasoning || item.validation_notes || 'ไม่มีคำอธิบายเพิ่มเติม';
              const reviewTone = item.review_tone || (item.review_status === 'confirmed' ? 'live' : item.review_status === 'filtered' ? 'neutral' : 'warning');
              const reviewLabel = item.review_label || item.review_status || (l1Panel === 'accepted' ? 'Accepted' : 'Filtered');
              return (
                <button
                  className={`w-full rounded-xl border p-4 text-left transition-all ${isOpen ? 'border-sky-400 bg-sky-50 shadow-sm dark:bg-sky-950/30' : 'border-outline-variant/20 bg-surface-container-low hover:border-sky-300/50 hover:bg-surface-container'}`}
                  key={itemKey}
                  onClick={() => setL1FocusKey(isOpen ? null : itemKey)}
                  type="button"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="text-[11px] font-bold uppercase tracking-wider text-sky-700 dark:text-sky-300">{item.code || 'Unknown code'}</div>
                      <h5 className="mt-1 text-sm font-bold leading-snug text-on-surface">{item.name || 'ไม่ระบุชื่อปัญหา'}</h5>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <span className={`rounded-lg px-2.5 py-1 text-xs font-bold ${l1Panel === 'accepted' ? 'bg-green-100 text-green-900 dark:bg-green-950/50 dark:text-green-100' : 'bg-yellow-100 text-yellow-900 dark:bg-yellow-950/50 dark:text-yellow-100'}`}>
                        {l1Panel === 'accepted' ? 'ผ่าน' : 'ถูกคัดออก'}
                      </span>
                      <StatusBadge label={reviewLabel} tone={reviewTone} />
                      <span className="rounded-lg bg-surface-container-lowest px-2.5 py-1 text-xs font-bold text-on-surface">detector {formatDetectorScore(item.confidence)}</span>
                    </div>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {keywords.length ? keywords.map((keyword) => (
                      <span className="rounded-lg bg-sky-100 px-2 py-1 text-[11px] font-bold text-sky-900 dark:bg-sky-950/50 dark:text-sky-100" key={`${itemKey}-${keyword}`}>
                        {keyword}
                      </span>
                    )) : (
                      <span className="text-xs text-on-surface-variant">ไม่มี matched keyword</span>
                    )}
                  </div>
                  {isOpen && (
                    <div className="mt-4 grid gap-3 md:grid-cols-[180px_1fr]">
                      <div className="rounded-xl bg-surface-container-lowest p-3">
                        <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">L1 Decision</div>
                        <p className="mt-2 text-xs leading-relaxed text-on-surface">
                          detection level {item.detection_level || 'L1'}<br />
                          context {item.context_valid === false ? 'ยังไม่ผ่านบริบท' : 'ผ่านบริบท'}
                        </p>
                      </div>
                      <div className="rounded-xl bg-surface-container-lowest p-3">
                        <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Why This Item</div>
                        <p className="mt-2 text-xs leading-relaxed text-on-surface">{compactText(reasoning, 320)}</p>
                      </div>
                    </div>
                  )}
                </button>
              );
            }) : (
              <div className="rounded-xl bg-surface-container-low p-4 text-sm text-on-surface-variant">
                {l1Panel === 'accepted' ? 'ยังไม่มี candidate ที่ผ่านจาก L1' : 'ยังไม่มี candidate ที่ถูกคัดออกจาก L1/L2'}
              </div>
            )}
          </div>
        )}
      </>
    );
  } else if (selectedStep?.key === 'l2') {
    selectedStats.push(
      { label: 'Phase Time', value: formatDurationMs(selectedStep.durationMs), tone: info.l2_applied ? 'bg-violet-50 text-violet-700 dark:bg-violet-950/40 dark:text-violet-200' : 'bg-surface-container-low text-on-surface' },
      { label: 'Validated', value: `${info.l2_count || 0}`, tone: 'bg-surface-container-low text-on-surface' },
      { label: 'Filtered', value: `${filteredCount}`, tone: filteredCount ? 'bg-yellow-50 text-yellow-700 dark:bg-yellow-950/40 dark:text-yellow-200' : 'bg-surface-container-low text-on-surface' },
      { label: 'Review Load', value: `${reviewLoadCount}`, tone: reviewLoadCount ? 'bg-yellow-50 text-yellow-700 dark:bg-yellow-950/40 dark:text-yellow-200' : 'bg-surface-container-low text-on-surface' },
    );
    selectedNarrative = info.l2_applied
      ? 'L2 ใช้ semantic/context validation เพื่อลด false positives จาก L1 และคุม conflict ระหว่าง code ที่คล้ายกัน'
      : l2NotTriggered
        ? 'L2 พร้อมใช้งาน แต่เคสนี้ไม่มี conflict/candidate ที่ต้องเรียก semantic validation เพิ่ม จึงจบได้จาก L1'
        : 'รอบนี้ L2 ถูกข้ามเพราะ strategy เป็น baseline หรือ runtime ยังไม่พร้อมสำหรับ semantic validation';
    selectedBody = (
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl bg-surface-container-low p-4">
          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Phase Note</div>
          <p className="mt-2 text-sm leading-relaxed text-on-surface">{selectedStep.detail}</p>
        </div>
        <div className="rounded-xl bg-surface-container-low p-4">
          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Filtered Preview</div>
          <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">
            {filtered.length ? filtered.slice(0, 3).map(formatProblemLabel).join(', ') : 'ไม่มีรายการที่ถูกคัดออกในขั้น semantic/context'}
          </p>
        </div>
      </div>
    );
  } else if (selectedStep?.key === 'final') {
    selectedStats.push(
      { label: 'Phase Time', value: formatDurationMs(selectedStep.durationMs), tone: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-200' },
      { label: 'Final Problems', value: `${problems.length}`, tone: 'bg-surface-container-low text-on-surface' },
      { label: 'Evidence Retrieval', value: formatDurationMs(retrievalMs), tone: 'bg-sky-50 text-sky-700 dark:bg-sky-950/40 dark:text-sky-200' },
      { label: 'Total Runtime', value: formatDurationMs(totalRuntimeMs), tone: 'bg-surface-container-low text-on-surface' },
    );
    selectedNarrative = 'ขั้นนี้คือรายการ problem codes ที่ผ่านทุกชั้นแล้ว และถูกใช้ต่อสำหรับ evidence retrieval, score trace และ visualization อื่น ๆ';
    selectedBody = (
      <div className="mt-4 space-y-3">
        {problems.length ? problems.map((problem) => (
          <div className="rounded-xl bg-surface-container-low p-4" key={`${problem.code}-${problem.name}`}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="text-[11px] font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-300">{problem.code}</div>
                <h5 className="mt-1 text-sm font-bold leading-snug text-on-surface">{problem.name}</h5>
              </div>
              <span className="rounded-lg bg-surface-container-lowest px-2.5 py-1 text-xs font-bold text-on-surface">คะแนน detector {detectorScore(problem) === null ? '—' : formatNumber(detectorScore(problem))}</span>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-on-surface-variant">{compactText(problem.reasoning, 240)}</p>
          </div>
        )) : (
          <div className="rounded-xl bg-surface-container-low p-4 text-sm text-on-surface-variant">ยังไม่มี problem code ที่ผ่านถึงขั้น final</div>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="overflow-hidden rounded-xl bg-surface-container-low">
        <div className="relative overflow-hidden border-b border-outline-variant/20 bg-surface-container-lowest px-6 py-6">
          <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-teal-500 via-sky-400 to-emerald-500" />
          <div className="relative z-10 flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="text-[10px] font-bold uppercase tracking-widest text-teal-700">Runtime Flow</div>
              <h2 className="mt-1 font-headline text-2xl font-extrabold tracking-tight text-on-surface">System Pipeline</h2>
              <p className="mt-2 max-w-2xl text-sm leading-relaxed text-on-surface-variant">
                {hasResult ? 'Interactive realtime visual ของ H2L Detection Pipeline จากผลวิเคราะห์เคสปัจจุบัน' : 'กรุณาวิเคราะห์เคสเพื่อให้ runtime สร้าง flow, candidates และผลลัพธ์จริง'}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge label={runtime.status || 'runtime'} tone={statusTone(runtime.status)} />
              <StatusBadge label={info.l2_applied ? 'L2 Applied' : info.l2_requested ? 'L2 Degraded' : 'L1 Only'} tone={info.l2_applied ? 'live' : info.l2_requested ? 'warning' : 'neutral'} />
            </div>
          </div>
          <div className="relative z-10 mt-5 grid gap-3 md:grid-cols-4">
            <div className="rounded-lg bg-surface-container-low px-4 py-3">
              <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Candidates</div>
              <div className="mt-1 font-headline text-xl font-extrabold text-on-surface">{l1Total || '—'}</div>
            </div>
            <div className="rounded-lg bg-surface-container-low px-4 py-3">
              <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Filtered</div>
              <div className="mt-1 font-headline text-xl font-extrabold text-yellow-700">{hasResult ? filteredCount : '—'}</div>
            </div>
            <div className="rounded-lg bg-surface-container-low px-4 py-3">
              <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Evidence</div>
              <div className="mt-1 font-headline text-xl font-extrabold text-sky-700 dark:text-sky-300">{hasResult ? retrievedDocsCount : '—'}</div>
            </div>
            <div className="rounded-lg bg-surface-container-low px-4 py-3">
              <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Final</div>
              <div className="mt-1 font-headline text-xl font-extrabold text-teal-700">{hasResult ? problems.length : '—'}</div>
            </div>
          </div>
        </div>

        <div className="p-6">
          <div className="space-y-6">
            <div className="pipeline-grid relative min-h-[390px] overflow-hidden rounded-xl border border-outline-variant/30 bg-surface-container-lowest p-5">
              <div className="absolute inset-x-5 top-1/2 hidden h-1 -translate-y-1/2 rounded-full bg-surface-container-high lg:block">
                <div className="h-full rounded-full bg-gradient-to-r from-teal-500 via-sky-400 to-emerald-500 transition-all duration-700" style={{ width: `${pipelineProgress}%` }} />
                {hasResult && (
                  <>
                    <span className="pipeline-packet bg-teal-400" style={{ animationDelay: '0ms' }} />
                    <span className="pipeline-packet bg-sky-400" style={{ animationDelay: '700ms' }} />
                    <span className="pipeline-packet bg-emerald-400" style={{ animationDelay: '1400ms' }} />
                  </>
                )}
              </div>
              <div className="relative z-10 flex items-center justify-between gap-3">
                <div>
                  <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Live Execution Path</div>
                  <p className="mt-1 text-sm text-on-surface-variant">{hasResult ? `Phase ${activeStageCount}/${pipeSteps.length} กำลัง replay flow ล่าสุด` : 'Waiting for case analysis'}</p>
                </div>
                <button
                  className="rounded-lg bg-surface-container-high px-3 py-2 text-xs font-bold text-on-surface transition-colors hover:bg-surface-container-highest"
                  onClick={() => hasResult && setReplayKey((current) => current + 1)}
                  type="button"
                >
                  Replay
                </button>
              </div>

              <div className="relative z-10 mt-7 grid gap-3 lg:grid-cols-4">
                {pipeSteps.map((step, idx) => {
                  const isActive = hasResult && animPhase >= idx + 1;
                  const isOpen = expandedStep === idx;
                  const tone = stageTone[step.tone] || stageTone.slate;
                  return (
                    <button key={step.label} type="button" onClick={() => hasResult && setExpandedStep(isOpen ? null : idx)}
                      className={`group min-h-[210px] rounded-xl border p-4 text-left transition-all duration-500 ${isActive ? `${tone.border} ${tone.soft} ${tone.glow} opacity-100` : 'border-outline-variant/20 bg-surface-container-lowest opacity-55'} ${isOpen ? 'ring-2 ring-teal-600/40 ring-offset-2 ring-offset-surface-container-lowest' : ''}`}
                      style={{ transitionDelay: `${idx * 90}ms` }}>
                      <div className="flex items-start justify-between gap-3">
                        <span className={`pipeline-live-ring flex h-11 w-11 items-center justify-center rounded-lg transition-transform duration-300 ${isActive ? `${tone.icon} scale-100` : 'bg-surface-container-high text-on-surface-variant scale-90'}`}>
                          <span aria-hidden="true" className="material-symbols-outlined text-[22px]">{step.icon}</span>
                        </span>
                        <span className={`rounded bg-surface-container-lowest/70 px-2 py-1 text-[10px] font-bold uppercase tracking-wider ${step.status === 'complete' ? tone.text : step.status === 'skipped' ? 'text-on-surface-variant' : 'text-outline-variant'}`}>
                          {step.status === 'complete' ? 'Done' : step.status === 'skipped' ? 'Skip' : 'Wait'}
                        </span>
                      </div>
                      <div className={`mt-4 text-[10px] font-bold uppercase tracking-widest ${isActive ? tone.text : 'text-on-surface-variant'}`}>{step.eyebrow}</div>
                      <h3 className="mt-1 min-h-[40px] text-sm font-bold leading-snug text-on-surface">{step.label}</h3>
                      <div className={`mt-3 font-headline text-3xl font-extrabold transition-all duration-500 ${isActive ? tone.text : 'text-outline-variant'}`}>{isActive ? step.count : '—'}</div>
                      <div className="mt-2 text-[11px] font-semibold text-on-surface-variant">{formatDurationMs(step.durationMs)}</div>
                      <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-surface-container-high">
                        <div className={`h-full rounded-full transition-all duration-700 ${isActive ? tone.rail : 'bg-outline-variant/30'}`} style={{ width: isActive ? `${Math.min(100, 38 + idx * 18)}%` : '18%' }} />
                      </div>
                      {hasResult && <div className="mt-3 text-[11px] font-semibold text-on-surface-variant">{isOpen ? 'ซ่อนรายละเอียด' : 'ดูรายละเอียด'}</div>}
                    </button>
                  );
                })}
              </div>

              {hasResult && (
                <div className="relative z-10 mt-5 grid gap-3 md:grid-cols-[1fr_1.2fr]">
                  <div className="rounded-xl border border-outline-variant/25 bg-surface-container-lowest p-4 shadow-sm">
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Selected Node</div>
                        <h4 className="mt-1 font-headline font-bold text-on-surface">{selectedStep?.label}</h4>
                      </div>
                      <span className={`flex h-10 w-10 items-center justify-center rounded-lg ${selectedTone.icon}`}>
                        <span aria-hidden="true" className="material-symbols-outlined text-[21px]">{selectedStep?.icon}</span>
                      </span>
                    </div>
                    <div className="mt-4 flex flex-wrap gap-2">
                      {selectedStats.map((stat) => (
                        <div className={`rounded-lg px-3 py-2 ${stat.tone}`} key={`${selectedStep?.key}-${stat.label}`}>
                          <div className="text-[10px] font-bold uppercase tracking-widest opacity-80">{stat.label}</div>
                          <div className="mt-1 text-sm font-bold">{stat.value}</div>
                        </div>
                      ))}
                    </div>
                    <p className="mt-4 text-sm leading-relaxed text-on-surface-variant">{selectedNarrative}</p>
                    {selectedStep?.sub && selectedStep.key !== 'l1' && (
                      <p className="mt-4 rounded-xl bg-surface-container-low p-3 text-xs leading-relaxed text-on-surface">{selectedStep.sub}</p>
                    )}
                    {selectedBody}
                  </div>
                  <div className="rounded-xl border border-outline-variant/25 bg-surface-container-lowest p-4 shadow-sm">
                    <div className="flex items-center justify-between">
                      <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Flow Summary</div>
                      <span className="text-xs font-bold text-teal-700 dark:text-teal-300">{Math.round(pipelineProgress)}%</span>
                    </div>
                    <div className="mt-4 grid gap-2 sm:grid-cols-2">
                      {pipeSteps.map((step, idx) => {
                        const tone = stageTone[step.tone] || stageTone.slate;
                        const isSelected = selectedStepIndex === idx;
                        return (
                          <button
                            className={`rounded-xl border p-3 text-left transition-colors ${isSelected ? `${tone.border} ${tone.soft}` : 'border-outline-variant/20 bg-surface-container-low hover:bg-surface-container'}`}
                            key={`${step.label}-summary`}
                            onClick={() => hasResult && setExpandedStep(isSelected ? null : idx)}
                            type="button"
                          >
                            <div className="flex items-start justify-between gap-3">
                              <div>
                                <div className={`text-[10px] font-bold uppercase tracking-widest ${isSelected ? tone.text : 'text-on-surface-variant'}`}>{step.eyebrow}</div>
                                <div className="mt-1 text-sm font-bold text-on-surface">{step.label}</div>
                              </div>
                              <span className="rounded-lg bg-surface-container-lowest px-2 py-1 text-[11px] font-bold text-on-surface">
                                {formatDurationMs(step.durationMs)}
                              </span>
                            </div>
                            <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
                              <span className={`rounded-lg px-2 py-1 font-bold ${tone.soft} ${tone.text}`}>{typeof step.count === 'number' ? `${step.count} items` : step.count}</span>
                              <span className="text-on-surface-variant">
                                {step.key === 'l2' && l2NotTriggered ? 'no semantic escalation needed' : step.status === 'skipped' ? 'semantic stage skipped' : 'measured runtime'}
                              </span>
                            </div>
                          </button>
                        );
                      })}
                    </div>
                    <div className="mt-4 flex flex-wrap items-center gap-2">
                      <span className="rounded-lg bg-sky-50 px-3 py-1 text-xs font-bold text-sky-700 dark:bg-sky-950/40 dark:text-sky-300">Evidence Retrieval {formatDurationMs(retrievalMs)}</span>
                      <span className="rounded-lg bg-surface-container-low px-3 py-1 text-xs font-bold text-on-surface">Total Runtime {formatDurationMs(totalRuntimeMs)}</span>
                    </div>
                    <p className="mt-3 text-xs leading-relaxed text-on-surface-variant">
                      แต่ละการ์ดด้านบนแสดงเวลา phase จริงจากเคสล่าสุด คุณกดเลือก phase เพื่อให้ Selected Node เปลี่ยนรายละเอียดตามขั้นที่สนใจได้ทันที
                    </p>
                  </div>
                </div>
              )}
            </div>

            <aside className="rounded-xl border border-outline-variant/25 bg-surface-container-lowest p-5">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Realtime Telemetry</div>
                  <h3 className="mt-1 font-headline font-bold text-on-surface">Runtime Pulse</h3>
                </div>
                <span className={`h-3 w-3 rounded-full ${hasResult ? 'animate-pulse bg-teal-500' : 'bg-outline-variant'}`} />
              </div>
              <div className="mt-5 space-y-4">
                <div>
                  <div className="flex items-center justify-between text-xs font-bold">
                    <span className="text-on-surface-variant">L2 Retention</span>
                    <span className="text-on-surface">{hasResult && l1Total ? formatPercent(l2Retention) : 'N/A'}</span>
                  </div>
                  <SegmentedBar value={hasResult ? l2Retention : 0} tone={info.l2_applied ? 'teal' : 'warning'} />
                </div>
                <div>
                  <div className="flex items-center justify-between text-xs font-bold">
                    <span className="text-on-surface-variant">Evidence Loaded</span>
                    <span className="text-on-surface">{retrievedDocsCount}</span>
                  </div>
                  <SegmentedBar value={Math.min(1, retrievedDocsCount / 5)} tone="teal" />
                </div>
                <div>
                  <div className="flex items-center justify-between text-xs font-bold">
                    <span className="text-on-surface-variant">{ambiguitySummary.label || 'Review Load'}</span>
                    <span className={reviewLoadToneClass}>{reviewLoadCount}</span>
                  </div>
                  <SegmentedBar value={Math.min(1, reviewLoadCount / 5)} tone={reviewLoadTone} />
                  <div className="mt-1 text-[11px] leading-relaxed text-on-surface-variant">{reviewLoadHint}</div>
                </div>
              </div>
              <div className="mt-5 rounded-lg bg-surface-container-low p-4">
                <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Stage Log</div>
                <div className="mt-3 space-y-2">
                  {pipeSteps.map((step, index) => {
                    const isActive = hasResult && animPhase >= index + 1;
                    const tone = stageTone[step.tone] || stageTone.slate;
                    return (
                      <div key={`${step.label}-log`} className="flex items-center justify-between gap-3 text-xs">
                        <div className="flex items-center gap-3">
                          <span className={`h-2.5 w-2.5 rounded-full ${isActive ? tone.rail : 'bg-outline-variant/40'}`} />
                          <span className={isActive ? 'font-bold text-on-surface' : 'text-on-surface-variant'}>{step.label}</span>
                        </div>
                        <span className="font-medium text-on-surface-variant">{formatDurationMs(step.durationMs)}</span>
                      </div>
                    );
                  })}
                </div>
              </div>
            </aside>
          </div>
        </div>

        {/* Metrics */}
        <div className="grid gap-3 border-t border-outline-variant/20 p-6 lg:grid-cols-4">
          <MetricTile label="Review Load" value={reviewLoadCount} hint={reviewLoadHint} tone={reviewLoadCount ? 'bg-yellow-50 dark:bg-yellow-950/40' : 'bg-surface-container-lowest'} />
          <MetricTile label="Filtered" value={filteredCount} hint="context/polarity filtered" tone={filteredCount ? 'bg-yellow-50 dark:bg-yellow-950/40' : 'bg-surface-container-lowest'} />
          <MetricTile label="Retrieved Docs" value={retrievedDocsCount} hint="real runtime retrieval" />
          <MetricTile label="Runtime" value={runtime.status || 'N/A'} hint={runtime.stage || 'stage'} tone={runtime.status === 'ready' ? 'bg-surface-container-lowest' : 'bg-surface-container-lowest'} />
        </div>
      </section>
      <CandidateFilterPanel displayResult={displayResult} />
    </div>
  );
}

function ProcessingCasePanel({ request, runtimeStatus, triagePreview = null, onAdoptTriage }) {
  const [elapsedMs, setElapsedMs] = useState(0);

  useEffect(() => {
    const interval = window.setInterval(() => {
      setElapsedMs(Math.max(0, Date.now() - request.startedAt));
    }, 250);
    return () => window.clearInterval(interval);
  }, [request.startedAt]);

  const elapsedSeconds = elapsedMs / 1000;
  const runtimeTone = statusTone(runtimeStatus.status);

  return (
    <section aria-labelledby="processing-case-title" className="mb-6 overflow-hidden rounded-xl border border-teal-500/25 bg-surface-container-lowest shadow-sm">
      <div className="processing-grid relative p-5">
        <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-teal-500 via-sky-400 to-emerald-500" />
        <div className="relative z-10 flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="processing-core flex h-14 w-14 items-center justify-center rounded-lg bg-teal-600 text-white shadow-[0_18px_38px_-20px_rgba(13,148,136,0.8)]">
              <span aria-hidden="true" className="material-symbols-outlined text-[28px]">data_object</span>
            </div>
            <div>
              <div className="text-xs font-bold uppercase tracking-widest text-teal-700 dark:text-teal-300">Processing request</div>
              <h3 className="mt-1 font-headline text-xl font-extrabold text-on-surface" id="processing-case-title">กำลังประมวลผลเคสจริง</h3>
              <p className="mt-1 max-w-2xl text-sm leading-relaxed text-on-surface-variant">
                ส่งคำขอแล้ว กำลังรอผลวิเคราะห์และหลักฐานจาก API
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge label={`ผ่านไป ${elapsedSeconds.toFixed(1)} วินาที`} tone="neutral" />
            <StatusBadge label={`สถานะระบบล่าสุด: ${runtimeStatus.status || 'ไม่ทราบ'}`} tone={runtimeTone} />
          </div>
        </div>

        <div className="relative z-10 mt-5 overflow-hidden rounded-lg bg-surface-container-low p-3">
          <div aria-label="กำลังรอผลจาก API" className="flex items-center gap-3 text-sm font-semibold text-on-surface" role="status">
            <span aria-hidden="true" className="material-symbols-outlined text-xl text-teal-700 motion-safe:animate-spin dark:text-teal-300">progress_activity</span>
            กำลังรอผลการประมวลผล
          </div>
          <p className="mt-2 text-sm leading-relaxed text-on-surface-variant">API ส่งผลเมื่อประมวลผลเสร็จ จึงยังระบุขั้นตอนปัจจุบัน เปอร์เซ็นต์ หรือเวลาที่เหลือไม่ได้</p>
        </div>

        <div className="relative z-10 mt-4">
          <div className="rounded-lg bg-surface-container-low p-4">
            <h4 className="text-sm font-semibold text-on-surface">การตั้งค่าที่ส่งในคำขอนี้</h4>
            <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2 xl:grid-cols-4">
              {[
                ['ข้อความเคส', `${request.caseLength} ตัวอักษร`],
                ['วิธีค้นคืน', request.strategy],
                ['อ่านบริบท L2', request.enableL2 ? request.l2Model : 'ปิด'],
                ['จำนวนหลักฐาน', `Top ${request.topK}`],
              ].map(([label, value]) => <div className="min-w-0 rounded bg-surface-container-lowest p-3" key={label}><dt className="text-xs text-on-surface-variant">{label}</dt><dd className="mt-1 break-words font-semibold text-on-surface">{value}</dd></div>)}
            </dl>
          </div>
        </div>

        <LiveTriageSnapshotCard triagePreview={triagePreview} onAdoptTriage={onAdoptTriage} />
      </div>
    </section>
  );
}

function ProblemDocumentMatrix({ caseText, problems, docs }) {
  const topProblems = useMemo(
    () => [...(problems || [])].sort((a, b) => Number(b.confidence || 0) - Number(a.confidence || 0)).slice(0, 6),
    [problems],
  );
  const topDocs = useMemo(
    () => [...(docs || [])].slice(0, 6),
    [docs],
  );
  const matrixCells = useMemo(() => topProblems.flatMap((problem) => (
    topDocs.map((doc) => {
      const evidence = (doc.matched_problem_evidence || []).find((item) => item.code === problem.code) || null;
      const supportScore = lexicalEvidenceCount(evidence);
      return {
        id: `${problem.code}__${doc.id}`,
        problem,
        doc,
        evidence,
        supportScore,
      };
    })
  )), [topDocs, topProblems]);
  const maxRecordedMatches = Math.max(0, ...matrixCells.map((cell) => cell.supportScore ?? 0));
  const strongestCell = matrixCells
    .filter((cell) => cell.evidence)
    .sort((a, b) => (b.supportScore ?? -1) - (a.supportScore ?? -1) || Number(a.doc.rank || 999) - Number(b.doc.rank || 999))[0] || null;
  const [selection, setSelection] = useState({ type: 'cell', problemCode: strongestCell?.problem.code || topProblems[0]?.code || '', docId: strongestCell?.doc.id || topDocs[0]?.id || '' });
  const activeCell = matrixCells.find((cell) => cell.problem.code === selection.problemCode && cell.doc.id === selection.docId) || strongestCell || null;
  const activeProblem = topProblems.find((problem) => problem.code === selection.problemCode) || activeCell?.problem || topProblems[0] || null;
  const activeDoc = topDocs.find((doc) => doc.id === selection.docId) || activeCell?.doc || topDocs[0] || null;
  const rowSupportCount = (problemCode) => matrixCells.filter((cell) => cell.problem.code === problemCode && cell.evidence).length;
  const colSupportCount = (docId) => matrixCells.filter((cell) => cell.doc.id === docId && cell.evidence).length;
  const docCoverageLeader = [...topDocs]
    .filter((doc) => colSupportCount(doc.id) > 0)
    .sort((a, b) => colSupportCount(b.id) - colSupportCount(a.id) || Number(a.rank || 999) - Number(b.rank || 999))[0] || null;
  const problemCoverageLeader = [...topProblems]
    .filter((problem) => rowSupportCount(problem.code) > 0)
    .sort((a, b) => rowSupportCount(b.code) - rowSupportCount(a.code) || Number(b.confidence || 0) - Number(a.confidence || 0))[0] || null;
  const activeModeLabel = activeCell?.evidence ? 'ระบบบันทึกการเชื่อมโยง' : 'ไม่มีบันทึกการเชื่อมโยง';

  return (
    <div className="rounded-xl border border-outline-variant/20 bg-surface-container-lowest p-4 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Problem-Document Matrix</div>
          <h3 className="mt-1 break-words font-headline text-xl font-extrabold text-on-surface">Case Evidence Structure</h3>
          <p className="mt-1 max-w-3xl text-sm leading-relaxed text-on-surface-variant">
            แสดงการเชื่อมโยงที่ runtime บันทึกระหว่างประเด็นกับเอกสาร สีอ้างอิงจำนวนคำและคำจากชื่อที่จับคู่ได้ ไม่ใช่ระดับความเกี่ยวข้องที่ผู้เชี่ยวชาญตัดสินหรือความถูกต้องทางคลินิก
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <StatusBadge label={`${topProblems.length} problems`} tone={topProblems.length ? 'live' : 'warning'} />
          <StatusBadge label={`${topDocs.length} docs`} tone={topDocs.length ? 'live' : 'warning'} />
          <StatusBadge label={strongestCell ? 'matrix ready' : 'no support links'} tone={strongestCell ? 'live' : 'warning'} />
        </div>
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-3">
        <div className="rounded-xl bg-surface-container-low p-4">
          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Case Query</div>
          <p className="mt-2 text-sm leading-relaxed text-on-surface">{compactText(caseText, 180) || 'ไม่มีข้อความเคส'}</p>
        </div>
        <div className="rounded-xl bg-surface-container-low p-4">
          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Most Supported Problem</div>
          <div className="mt-2 font-headline text-lg font-extrabold text-on-surface">{problemCoverageLeader?.code || 'N/A'}</div>
          <p className="mt-1 text-sm leading-relaxed text-on-surface-variant">
            {problemCoverageLeader ? `${problemCoverageLeader.name || 'ไม่ระบุชื่อ'} · support ${rowSupportCount(problemCoverageLeader.code)} docs` : 'ยังไม่มี problem ที่เชื่อมกับ evidence'}
          </p>
        </div>
        <div className="rounded-xl bg-surface-container-low p-4">
          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Most Reused Document</div>
          <div className="mt-2 font-headline text-lg font-extrabold text-on-surface">{docCoverageLeader ? `D${docCoverageLeader.rank}` : 'N/A'}</div>
          <p className="mt-1 text-sm leading-relaxed text-on-surface-variant">
            {docCoverageLeader ? `${compactText(docCoverageLeader.title || docCoverageLeader.source || 'ไม่ระบุชื่อ', 42)} · support ${colSupportCount(docCoverageLeader.id)} problems` : 'ยังไม่มี evidence doc ที่เชื่อมกับ problem'}
          </p>
        </div>
      </div>

      <div className="mt-4 grid gap-4 2xl:grid-cols-[minmax(0,1.2fr)_minmax(340px,0.82fr)]">
        <div className="overflow-hidden rounded-xl border border-outline-variant/20 bg-surface-container-low p-3 sm:p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Matrix Reading</div>
              <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">แถว = ประเด็น, คอลัมน์ = เอกสาร · สีเข้ม = จำนวนคำที่จับคู่มากในชุดนี้ · ไม่มีค่าใช้ —</p>
            </div>
            <div className="flex items-center gap-2 text-[11px] font-bold text-on-surface-variant">
              <span className="rounded bg-surface-container-high px-2 py-1">— ไม่บันทึกจำนวน</span>
              <span className="rounded bg-teal-100 px-2 py-1 text-teal-900 dark:bg-teal-950/60 dark:text-teal-100">0 คำ</span>
              <span className="rounded bg-teal-600 px-2 py-1 text-white">สูงสุด {maxRecordedMatches} คำ</span>
            </div>
          </div>
          <div className="overflow-x-auto">
            <div
              className="grid gap-2"
              style={{
                gridTemplateColumns: `minmax(210px, 1.3fr) repeat(${Math.max(1, topDocs.length)}, minmax(110px, 1fr))`,
                minWidth: `${Math.max(560, 240 + (topDocs.length * 120))}px`,
              }}
            >
              <div className="rounded-lg bg-surface-container-high px-3 py-3 text-[11px] font-bold uppercase tracking-widest text-on-surface-variant">Problem \\ Doc</div>
              {topDocs.map((doc) => {
                const isSelectedCol = selection.docId === doc.id;
                return (
                  <button
                    className={`rounded-lg px-3 py-3 text-left transition-all ${isSelectedCol ? 'bg-sky-100 text-sky-950 shadow-sm dark:bg-sky-950/50 dark:text-sky-100' : 'bg-surface-container-high text-on-surface hover:bg-surface-container'}`}
                    key={`matrix-doc-${doc.id}`}
                    onClick={() => setSelection({ type: 'doc', problemCode: activeProblem?.code || topProblems[0]?.code || '', docId: doc.id })}
                    type="button"
                  >
                    <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">D{doc.rank}</div>
                    <div className="mt-1 text-xs font-bold leading-snug">{compactText(doc.title || doc.source || `Doc ${doc.rank}`, 28)}</div>
                    <div className="mt-2 text-[10px] text-on-surface-variant">support {colSupportCount(doc.id)}</div>
                  </button>
                );
              })}

              {topProblems.map((problem) => (
                <React.Fragment key={`matrix-row-${problem.code}`}>
                  <button
                    className={`rounded-lg px-3 py-3 text-left transition-all ${selection.problemCode === problem.code ? 'bg-teal-50 text-teal-950 shadow-sm dark:bg-teal-950/40 dark:text-teal-100' : 'bg-surface-container-high text-on-surface hover:bg-surface-container'}`}
                    onClick={() => setSelection({ type: 'problem', problemCode: problem.code, docId: activeDoc?.id || topDocs[0]?.id || '' })}
                    type="button"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-headline text-sm font-extrabold">{problem.code}</span>
                      <span className="rounded bg-surface-container-lowest px-2 py-0.5 text-[10px] font-bold text-on-surface-variant">{rowSupportCount(problem.code)} docs</span>
                    </div>
                    <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">{compactText(problem.name, 70)}</p>
                  </button>
                  {topDocs.map((doc) => {
                    const cell = matrixCells.find((item) => item.problem.code === problem.code && item.doc.id === doc.id);
                    const isActive = activeCell?.id === cell?.id;
                    const hasEvidence = Boolean(cell?.evidence);
                    const hasCount = cell?.supportScore !== null && cell?.supportScore !== undefined;
                    const intensity = hasCount && maxRecordedMatches > 0 ? cell.supportScore / maxRecordedMatches : 0;
                    const bgStyle = hasCount
                      ? { backgroundColor: `rgba(20, 184, 166, ${0.12 + intensity * 0.52})` }
                      : undefined;
                    return (
                      <button
                        className={`min-h-[88px] rounded-lg border px-3 py-3 text-left transition-all ${isActive ? 'border-teal-600 ring-2 ring-teal-600/20' : 'border-outline-variant/20'} ${hasEvidence ? 'text-slate-950 dark:text-white' : 'bg-surface-container-lowest text-on-surface-variant hover:bg-surface-container'}`}
                        key={cell?.id || `${problem.code}-${doc.id}`}
                        onClick={() => setSelection({ type: 'cell', problemCode: problem.code, docId: doc.id })}
                        style={bgStyle}
                        type="button"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[10px] font-bold uppercase tracking-widest">{hasEvidence ? 'linked' : 'empty'}</span>
                          <span className="text-[11px] font-bold">{hasCount ? `${cell.supportScore} คำ` : '—'}</span>
                        </div>
                        <div className="mt-2 text-xs leading-relaxed">
                          {hasCount ? `${cell.evidence.matched_keywords.length} keyword · ${cell.evidence.matched_name_terms.length} name` : hasEvidence ? 'บันทึกลิงก์ แต่ไม่ระบุจำนวนคำ' : 'ไม่มีบันทึกการเชื่อมโยง'}
                        </div>
                      </button>
                    );
                  })}
                </React.Fragment>
              ))}
            </div>
          </div>
        </div>

        <div className="space-y-3">
          <div className="rounded-xl bg-surface-container-low p-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Selected Relation</div>
                <div className="mt-2 font-headline text-2xl font-extrabold text-on-surface">
                  {activeProblem?.code || 'N/A'} ↔ {activeDoc ? `D${activeDoc.rank}` : 'N/A'}
                </div>
              </div>
              <StatusBadge label={activeModeLabel} tone={activeCell?.evidence ? 'live' : 'warning'} />
            </div>
            <p className="mt-2 text-sm leading-relaxed text-on-surface-variant">
              {activeCell?.evidence
                ? 'ระบบบันทึกการจับคู่คำหรือชื่อระหว่างประเด็นกับเอกสาร ผู้ทบทวนต้องอ่านเนื้อหาเพื่อยืนยันความเกี่ยวข้อง'
                : 'ต้นทางไม่มีบันทึกการเชื่อมโยงในช่องนี้ เอกสารอาจยังเกี่ยวข้องและต้องอ่านเนื้อหาประกอบ'}
            </p>
          </div>

          <div className="rounded-xl bg-surface-container-low p-4">
            <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Problem View</div>
            <div className="mt-2 text-sm font-bold text-on-surface">{activeProblem?.code || 'N/A'} · {activeProblem?.name || 'ไม่ระบุชื่อ'}</div>
            <div className="mt-3 grid gap-2 text-sm text-on-surface-variant">
              <div className="rounded-lg bg-surface-container-lowest p-3">คะแนน detector <span className="font-bold text-on-surface">{detectorScore(activeProblem || {}) === null ? '—' : formatNumber(detectorScore(activeProblem))}</span> · ไม่ใช่ความน่าจะเป็นทางคลินิก</div>
              <div className="rounded-lg bg-surface-container-lowest p-3">support docs <span className="font-bold text-on-surface">{activeProblem ? rowSupportCount(activeProblem.code) : 0}</span></div>
              <div className="rounded-lg bg-surface-container-lowest p-3">{compactText(activeProblem?.reasoning || problemInterpretation(activeProblem || {}), 220)}</div>
            </div>
          </div>

          <div className="rounded-xl bg-surface-container-low p-4">
            <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Document View</div>
            <div className="mt-2 text-sm font-bold text-on-surface">{activeDoc ? `D${activeDoc.rank}` : 'N/A'} · {compactText(activeDoc?.title || activeDoc?.source || 'ไม่ระบุชื่อเอกสาร', 52)}</div>
            <div className="mt-3 grid gap-2 text-sm text-on-surface-variant">
              <div className="rounded-lg bg-surface-container-lowest p-3">support problems <span className="font-bold text-on-surface">{activeDoc ? colSupportCount(activeDoc.id) : 0}</span></div>
              <div className="rounded-lg bg-surface-container-lowest p-3">score <span className="font-bold text-on-surface">{formatNumber(activeDoc?.h2l_final_score ?? activeDoc?.score, 3)}</span></div>
              <div className="break-words rounded-lg bg-surface-container-lowest p-3">{compactText(activeDoc?.snippet || activeDoc?.content, 220) || 'ไม่มี snippet'}</div>
            </div>
          </div>

          <div className="rounded-xl bg-surface-container-low p-4">
            <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Cell Evidence</div>
            {activeCell?.evidence ? (
              <div className="mt-3 space-y-2 text-sm text-on-surface-variant">
                <div className="rounded-lg bg-surface-container-lowest p-3">matched keywords <span className="font-bold text-on-surface">{(activeCell.evidence.matched_keywords || []).join(', ') || 'ไม่มี'}</span></div>
                <div className="rounded-lg bg-surface-container-lowest p-3">matched name terms <span className="font-bold text-on-surface">{(activeCell.evidence.matched_name_terms || []).join(', ') || 'ไม่มี'}</span></div>
                <div className="rounded-lg bg-surface-container-lowest p-3">support score <span className="font-bold text-on-surface">{activeCell.supportScore}</span></div>
              </div>
            ) : (
              <div className="mt-3 rounded-lg bg-surface-container-lowest p-3 text-sm leading-relaxed text-on-surface-variant">
                doc นี้ยังไม่ถูกบันทึกว่า support problem นี้โดยตรง จึงเหมาะใช้ดูช่องว่างของ retrieval มากกว่าการยืนยันเชิงหลักฐาน
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function AuditAndFinalizePanel({
  auditLoading,
  auditPacket,
  disabled,
  expertOverrideAdded,
  expertOverrideRejected,
  finalizeLoading,
  onPrepareAudit,
  onSubmitReview,
  publicPreview,
  reviewSummary,
  reviewerNote,
  setExpertOverrideAdded,
  setExpertOverrideRejected,
  setReviewerNote,
  setZeroFindingAcknowledged,
  signoffPacket,
  zeroFindingAcknowledged,
}) {
  const busy = auditLoading || finalizeLoading;
  const interactionDisabled = disabled || publicPreview || busy;
  const reviewComplete = reviewSummary.pending === 0 && (reviewSummary.total > 0 || zeroFindingAcknowledged);
  const submitDisabled = interactionDisabled || !reviewComplete || Boolean(signoffPacket);

  return (
    <section className="mt-5 rounded-lg bg-surface-container-low p-5 sm:p-6" id="audit-finalize-section" aria-labelledby="professional-review-title">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span aria-hidden="true" className="material-symbols-outlined text-[21px] text-teal-700 dark:text-teal-300">fact_check</span>
            <h2 className="font-headline text-lg font-bold text-on-surface" id="professional-review-title">การทบทวนโดยผู้ปฏิบัติงาน</h2>
          </div>
          <p className="mt-1 text-sm text-on-surface-variant">บันทึกประเด็นที่แตกต่างจากผลของระบบก่อนส่งเข้าสู่การทบทวนโดยผู้เชี่ยวชาญ</p>
        </div>
        <StatusBadge label={signoffPacket ? 'ส่งเพื่อทบทวนแล้ว' : 'รอการทบทวน'} tone={signoffPacket ? 'live' : 'warning'} />
      </div>

      {publicPreview && (
        <div className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-900 dark:bg-amber-950/40 dark:text-amber-100">
          โหมดสาธิตภายนอกปิดการจัดเตรียม audit packet และการส่งผลเพื่อทบทวน
        </div>
      )}

      <div className="mt-5 grid grid-cols-2 gap-px overflow-hidden rounded-lg bg-slate-200 dark:bg-slate-700 sm:grid-cols-4" aria-label="สรุปสถานะการทบทวนประเด็น">
        {[
          { label: 'รับไว้', value: reviewSummary.accepted, tone: 'text-emerald-700 dark:text-emerald-300' },
          { label: 'ต้องทบทวน', value: reviewSummary.review, tone: 'text-amber-700 dark:text-amber-300' },
          { label: 'ไม่นำไปใช้', value: reviewSummary.excluded, tone: 'text-slate-700 dark:text-slate-200' },
          { label: 'ยังไม่ระบุ', value: reviewSummary.pending, tone: reviewSummary.pending ? 'text-red-700 dark:text-red-300' : 'text-emerald-700 dark:text-emerald-300' },
        ].map((item) => (
          <div className="bg-white px-3 py-3 text-center dark:bg-slate-900" key={item.label}>
            <strong className={`block text-xl tabular-nums ${item.tone}`}>{item.value}</strong>
            <span className="mt-0.5 block text-xs text-on-surface-variant">{item.label}</span>
          </div>
        ))}
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-[minmax(0,1.25fr)_minmax(300px,0.75fr)]">
        <div className="rounded-lg bg-white p-4 dark:bg-slate-900">
          <div className="grid gap-4 md:grid-cols-2">
            <label className="block">
              <span className="mb-1.5 block text-sm font-semibold text-on-surface">เพิ่มประเด็นที่ระบบไม่พบ</span>
              <input
                className="min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-on-surface focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20 dark:border-slate-700 dark:bg-slate-950"
                autoComplete="off"
                disabled={interactionDisabled}
                name="expert-override-added"
                onChange={(event) => setExpertOverrideAdded(event.target.value)}
                placeholder="เช่น 0102, F32"
                type="text"
                value={expertOverrideAdded}
              />
              <span className="mt-1 block text-xs text-on-surface-variant">คั่นหลายรหัสด้วยเครื่องหมายจุลภาค</span>
            </label>
            <label className="block">
              <span className="mb-1.5 block text-sm font-semibold text-on-surface">เพิ่มรหัสที่ไม่นำไปใช้</span>
              <input
                className="min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-on-surface focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20 dark:border-slate-700 dark:bg-slate-950"
                autoComplete="off"
                disabled={interactionDisabled}
                name="expert-override-rejected"
                onChange={(event) => setExpertOverrideRejected(event.target.value)}
                placeholder="เช่น Z63"
                type="text"
                value={expertOverrideRejected}
              />
              <span className="mt-1 block text-xs text-on-surface-variant">ใช้เมื่อข้อมูลจริงไม่สนับสนุนข้อเสนอของระบบ</span>
            </label>
          </div>

          <label className="mt-4 block">
            <span className="mb-1.5 block text-sm font-semibold text-on-surface">บันทึกของผู้ทบทวน</span>
            <textarea
              className="min-h-28 w-full rounded-lg border border-slate-300 bg-white p-3 text-sm text-on-surface focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20 dark:border-slate-700 dark:bg-slate-950"
              autoComplete="off"
              disabled={interactionDisabled}
              name="reviewer-note"
              onChange={(event) => setReviewerNote(event.target.value)}
              placeholder="บันทึกข้อสังเกต การตรวจสอบเพิ่มเติม หรือเหตุผลประกอบการตัดสินใจ"
              value={reviewerNote}
            />
          </label>

          {reviewSummary.total === 0 && (
            <label className="mt-4 flex min-h-12 items-start gap-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-950 dark:bg-amber-950/40 dark:text-amber-100">
              <input
                checked={zeroFindingAcknowledged}
                className="mt-0.5 h-5 w-5 rounded border-amber-400 text-teal-700 focus:ring-teal-600"
                disabled={interactionDisabled}
                onChange={(event) => setZeroFindingAcknowledged(event.target.checked)}
                type="checkbox"
              />
              <span>
                <strong className="block">ยืนยันการตรวจกรณีไม่พบประเด็น</strong>
                <span className="mt-0.5 block leading-relaxed">ตรวจข้อมูลต้นฉบับและบริบทความปลอดภัยแล้ว และไม่พบประเด็นเพิ่มเติมจากข้อมูลที่มี</span>
              </span>
            </label>
          )}

          <div className="mt-4 flex flex-wrap justify-end gap-2">
            <button
              className="min-h-11 rounded-lg bg-slate-100 px-4 py-2 text-sm font-semibold text-slate-700 transition-colors hover:bg-slate-200 disabled:opacity-50 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              disabled={interactionDisabled}
              onClick={onPrepareAudit}
              type="button"
            >
              {auditLoading ? 'กำลังจัดเตรียม…' : 'จัดเตรียมข้อมูลสำหรับทบทวนซ้ำ'}
            </button>
            <button
              className="min-h-11 rounded-lg bg-[#0d2734] px-5 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#16394a] disabled:cursor-not-allowed disabled:bg-slate-400"
              aria-describedby="review-submit-help"
              disabled={submitDisabled}
              onClick={onSubmitReview}
              type="button"
            >
              {finalizeLoading ? 'กำลังส่ง…' : 'ส่งเพื่อให้ผู้เชี่ยวชาญทบทวน'}
            </button>
          </div>
          <p className={`mt-2 text-right text-xs ${reviewComplete ? 'text-on-surface-variant' : 'font-semibold text-amber-700 dark:text-amber-300'}`} id="review-submit-help">
            {signoffPacket
              ? 'ส่งข้อมูลชุดนี้แล้ว แก้ไขบันทึกหรือสถานะ finding เพื่อจัดเตรียมฉบับใหม่'
              : reviewComplete
                ? 'พร้อมส่งเมื่อข้อมูลเคสและการตั้งค่าตรงกับผลวิเคราะห์ปัจจุบัน'
                : reviewSummary.total === 0
                  ? 'กรุณายืนยันว่าได้ตรวจข้อมูลต้นฉบับและบริบทความปลอดภัยแล้ว'
                  : `กรุณาระบุสถานะ finding ที่เหลือ ${reviewSummary.pending} รายการก่อนส่ง`}
          </p>
        </div>

        <aside className="rounded-lg bg-white p-4 dark:bg-slate-900">
          <h3 className="font-semibold text-on-surface">สถานะการทบทวน</h3>
          <div className="mt-3 space-y-2 text-sm text-on-surface-variant">
            {[
              { label: 'วิเคราะห์เคสปัจจุบันแล้ว', done: !disabled },
              { label: 'ระบุสถานะประเด็นครบแล้ว', done: reviewComplete },
              { label: 'บันทึกข้อสังเกตหรือ override (ถ้ามี)', done: Boolean(reviewerNote.trim() || expertOverrideAdded.trim() || expertOverrideRejected.trim() || signoffPacket) },
              { label: 'ส่งเข้าสู่ human review', done: Boolean(signoffPacket) },
            ].map((item) => (
              <div className="flex items-start gap-2" key={item.label}>
                <span aria-hidden="true" className={`material-symbols-outlined mt-0.5 text-[18px] ${item.done ? 'text-emerald-600 dark:text-emerald-300' : 'text-slate-300 dark:text-slate-600'}`}>{item.done ? 'check_circle' : 'radio_button_unchecked'}</span>
                <span>{item.label}</span>
              </div>
            ))}
          </div>

          {auditPacket && (
            <details className="clinical-details mt-4 rounded-lg bg-slate-50 p-3 dark:bg-slate-800/70">
              <summary className="flex min-h-11 items-center justify-between gap-3 text-sm font-semibold text-on-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600">
                <span>Audit packet {auditPacket.audit_id}</span>
                <span aria-hidden="true" className="details-chevron material-symbols-outlined transition-transform">expand_more</span>
              </summary>
              <div className="mt-2 grid gap-1 text-xs text-on-surface-variant">
                <span className="mb-1 font-semibold text-on-surface">ผลการคัดกรองจากระบบ</span>
                <span>ระบบนำไปใช้: <strong>{(auditPacket.accepted_problems || []).length}</strong></span>
                <span>ระบบกรองออก: <strong>{(auditPacket.rejected_candidates || []).length}</strong></span>
                <span>เอกสารหลักฐาน: <strong>{(auditPacket.evidence_docs || []).length}</strong></span>
              </div>
              <pre className="mt-3 max-h-48 overflow-auto whitespace-pre-wrap rounded-md bg-slate-950 p-3 text-xs text-teal-200">{auditPacket.export_markdown}</pre>
            </details>
          )}

          {signoffPacket && (
            <div className="mt-4 rounded-lg bg-emerald-50 p-3 dark:bg-emerald-950/30">
              <StatusBadge label={signoffPacket.status} tone="live" />
              <div className="mt-3 space-y-2">
                {(signoffPacket.checklist || []).map((item) => (
                  <div className="flex items-start gap-2 text-sm text-on-surface-variant" key={item.item}>
                    <span aria-hidden="true" className={`material-symbols-outlined mt-0.5 text-[18px] ${item.done ? 'text-emerald-600' : 'text-amber-500'}`}>{item.done ? 'check_circle' : 'radio_button_unchecked'}</span>
                    <span>{item.item}{item.done === null && <small className="ml-2">ยังไม่บันทึกการทบทวน</small>}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </aside>
      </div>
    </section>
  );
}

function WorkspaceEmptyState({ actionLabel, disabled, icon = 'clinical_notes', message, onAction, title }) {
  return (
    <section className="workspace-result-empty page-enter flex min-h-[320px] flex-col items-center justify-center rounded-lg border border-dashed border-slate-300 bg-white px-5 py-12 text-center dark:border-slate-700 dark:bg-slate-900/60">
      <div className="flex h-14 w-14 items-center justify-center rounded-lg bg-teal-50 text-teal-700 dark:bg-teal-950/50 dark:text-teal-200">
        <span aria-hidden="true" className="material-symbols-outlined text-[28px]">{icon}</span>
      </div>
      <h2 className="mt-5 font-headline text-xl font-bold text-on-surface">{title}</h2>
      <p className="mt-2 max-w-xl text-sm leading-relaxed text-on-surface-variant">{message}</p>
      {onAction && (
        <button
          className="mt-6 min-h-11 rounded-lg bg-[#0d2734] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#16394a] disabled:bg-slate-400"
          disabled={disabled}
          onClick={onAction}
          type="button"
        >
          {actionLabel}
        </button>
      )}
    </section>
  );
}

function App() {
  const [caseDescription, setCaseDescription] = useState('');
  const [analyzedCase, setAnalyzedCase] = useState('');
  const [userAdjustedSpans, setUserAdjustedSpans] = useState([]);
  const [pendingAnchorSpan, setPendingAnchorSpan] = useState(null);
  const [analyzedUserAdjustedSpans, setAnalyzedUserAdjustedSpans] = useState([]);
  const [analyzedStrategy, setAnalyzedStrategy] = useState('h2l-hybrid');
  const [analyzedL2, setAnalyzedL2] = useState(true);
  const [analyzedL2Model, setAnalyzedL2Model] = useState(DEFAULT_L2_MODEL);
  const [analyzedTopK, setAnalyzedTopK] = useState(DEFAULT_DOC_TOP_K);
  const [selectedFamily, setSelectedFamily] = useState('hybrid');
  const [selectedMode, setSelectedMode] = useState('enhanced');
  const [enableL2, setEnableL2] = useState(true);
  const [selectedL2Model, setSelectedL2Model] = useState(DEFAULT_L2_MODEL);
  const [evidenceTopK, setEvidenceTopK] = useState(DEFAULT_DOC_TOP_K);
  const [loading, setLoading] = useState(false);
  const [pendingAnalysis, setPendingAnalysis] = useState(null);
  const [triagePreview, setTriagePreview] = useState(null);
  const [comparisonLoading, setComparisonLoading] = useState(false);
  const [comparisonRequests] = useState(createLatestRequestScope);
  const analyzeAbortRef = useRef(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [actionMessage, setActionMessage] = useState(null);
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const [activeTab, setActiveTab] = useState(() => workspaceFromLocation(window.location));
  const [evaluationSummary, setEvaluationSummary] = useState(null);
  const [evaluationLastSyncedAt, setEvaluationLastSyncedAt] = useState(null);
  const [evaluationLoadError, setEvaluationLoadError] = useState(false);
  const evaluationRequest = useRef(null);
  const [, setThesisStatus] = useState(null);
  const [runtimeStatus, setRuntimeStatus] = useState({ status: 'loading', stage: 'not-started', components: {}, errors: [] });
  const [theme, setTheme] = useState(() => localStorage.getItem('h2l-theme') || 'light');
  const [auditPacket, setAuditPacket] = useState(null);
  const [signoffPacket, setSignoffPacket] = useState(null);
  const [auditLoading, setAuditLoading] = useState(false);
  const [finalizeLoading, setFinalizeLoading] = useState(false);
  const [reviewerNote, setReviewerNote] = useState('');
  const [expertOverrideAdded, setExpertOverrideAdded] = useState('');
  const [expertOverrideRejected, setExpertOverrideRejected] = useState('');
  const [findingReviewStates, setFindingReviewStates] = useState({});
  const [zeroFindingAcknowledged, setZeroFindingAcknowledged] = useState(false);
  const publicOrigin = typeof window !== 'undefined' ? window.location.origin : '';
  const publicHostname = typeof window !== 'undefined' ? window.location.hostname : '';
  const isPublicPreview = PUBLIC_DEMO_MODE;
  const cancelPairedComparison = useCallback(() => {
    if (comparisonRequests.cancel()) setComparisonLoading(false);
  }, [comparisonRequests]);

  useEffect(() => () => { comparisonRequests.cancel(); }, [comparisonRequests]);

  const strategyPairs = runtimeStatus?.strategy_pairs || evaluationSummary?.strategy_pairs || DEFAULT_STRATEGY_PAIRS;
  const selectedPair = strategyPairs.find((pair) => pair.family === selectedFamily) || strategyPairs[0] || DEFAULT_STRATEGY_PAIRS[3];
  const selectedStrategy = selectedMode === 'baseline' ? selectedPair.baseline : selectedPair.enhanced;
  const selectedStrategyUnavailable = runtimeStatus?.strategy_options
    ?.find((option) => option.id === selectedStrategy)
    ?.available === false;
  const l2ModelOptions = runtimeStatus?.l2_model_options?.length
    ? runtimeStatus.l2_model_options
    : [{ id: DEFAULT_L2_MODEL, label: 'Typhoon 2 8B', detail: 'Current local baseline', parameters: '8.0B', size_gb: 4.58, available: false, default: true }];
  const selectedL2Option = l2ModelOptions.find((option) => option.id === selectedL2Model);
  const serializeUserAdjustedSpans = (spans) => JSON.stringify(
    (spans || [])
      .map((span) => ({
        start: Number(span.start || 0),
        end: Number(span.end || 0),
        text: String(span.text || ''),
      }))
      .sort((left, right) => left.start - right.start || left.end - right.end || left.text.localeCompare(right.text, 'th')),
  );
  const userAdjustedSignature = serializeUserAdjustedSpans(userAdjustedSpans);
  const analyzedUserAdjustedSignature = serializeUserAdjustedSpans(analyzedUserAdjustedSpans);
  const hasMatchingAnalysis = Boolean(result) && matchesAnalysisInputs(
    { caseText: caseDescription, spanSignature: userAdjustedSignature, strategy: selectedStrategy, enableL2, l2Model: selectedL2Model, topK: evidenceTopK },
    { caseText: analyzedCase, spanSignature: analyzedUserAdjustedSignature, strategy: analyzedStrategy, enableL2: analyzedL2, l2Model: analyzedL2Model, topK: analyzedTopK },
  );
  const activeWorkspace = explainabilityTabs.some((tab) => tab.id === activeTab) ? 'explainability' : activeTab;
  const navigateWorkspace = (workspaceId) => {
    const next = workspaceId === 'explainability' && explainabilityTabs.some((tab) => tab.id === activeTab)
      ? activeTab
      : workspaceFromHash(`#/${workspaceId}`);
    window.location.hash = `#/${next}`;
  };

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
    localStorage.setItem('h2l-theme', theme);
  }, [theme]);

  useEffect(() => {
    const onHashChange = () => {
      if (window.location.hash === '#main-content') return;
      setActiveTab(workspaceFromLocation(window.location));
    };
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  useEffect(() => {
    if (!runtimeStatus?.l2_model_options?.length) return;
    const current = runtimeStatus.l2_model_options.find((option) => option.id === selectedL2Model);
    if (current?.available) return;
    const fallback = runtimeStatus.l2_model_options.find((option) => option.default && option.available)
      || runtimeStatus.l2_model_options.find((option) => option.available);
    if (fallback) {
      cancelPairedComparison();
      setSelectedL2Model(fallback.id);
    }
  }, [runtimeStatus?.l2_model_options, selectedL2Model, cancelPairedComparison]);

  useEffect(() => {
    const nextHash = `#/${activeTab}`;
    if (window.location.hash !== nextHash) window.history.replaceState(null, '', nextHash);
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
  }, [activeTab]);

  const refreshEvaluationSummary = () => {
    evaluationRequest.current ??= fetchJson('/evaluation-summary', {}, 20000)
      .then(data => {
        setEvaluationSummary(data);
        setEvaluationLastSyncedAt(new Date().toISOString());
        setEvaluationLoadError(false);
        return data;
      })
      .catch(() => {
        setEvaluationLoadError(true);
        return null;
      })
      .finally(() => { evaluationRequest.current = null; });
    return evaluationRequest.current;
  };

  const refreshRuntime = async () => {
    try {
      const data = await fetchJson('/runtime/status', {}, 15000);
      setRuntimeStatus(data);
      return data;
    } catch (err) {
      setRuntimeStatus((current) => ({ ...current, status: 'error', stage: 'runtime/status unavailable', errors: [{ component: 'api', message: err.message }] }));
      return null;
    }
  };

  const refreshThesisStatus = async () => {
    try {
      const data = await fetchJson('/thesis/status', {}, 20000);
      setThesisStatus(data);
      if (data.runtime_status) setRuntimeStatus(data.runtime_status);
      return data;
    } catch (err) {
      setThesisStatus((current) => ({
        ...(current || {}),
        status: 'error',
        thesis_ready: false,
        interpretation: `อ่าน /thesis/status ไม่สำเร็จ: ${err.message}`,
        checks: [],
        features: [],
        blockers: [{ id: 'thesis_status', label: '/thesis/status unavailable', status: 'error' }],
      }));
      return null;
    }
  };

  useEffect(() => {
    let cancelled = false;
    const poll = async () => {
      if (cancelled || loading) return;
      await refreshRuntime();
    };
    poll();
    const interval = window.setInterval(poll, runtimeStatus.status === 'loading' ? 2000 : 15000);
    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
  }, [runtimeStatus.status, loading]);

  useEffect(() => {
    let cancelled = false;
    const poll = async () => {
      if (cancelled || loading) return;
      await refreshThesisStatus();
    };
    poll();
    const interval = window.setInterval(poll, 60000);
    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
  }, [loading]);

  useEffect(() => {
    let cancelled = false;
    const poll = async () => {
      if (cancelled || loading) return;
      await refreshEvaluationSummary();
    };
    poll();

    const isRuntimeWaiting = runtimeStatus.status === 'loading';
    const pollInterval = isRuntimeWaiting ? 2000 : 60000;

    const interval = window.setInterval(poll, pollInterval);
    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
  }, [activeTab, runtimeStatus.status, loading]);

  const analyzeCase = async () => {
    cancelPairedComparison();
    const trimmedCase = caseDescription.trim();
    if (!trimmedCase) {
      setResult(null);
      setAnalyzedCase('');
      setAnalyzedUserAdjustedSpans([]);
      setHasSubmitted(true);
      setError('กรุณาป้อนข้อมูลเคสก่อนเริ่มวิเคราะห์');
      return;
    }

    if (analyzeAbortRef.current) {
      analyzeAbortRef.current.abort(new DOMException('Superseded by new analysis', 'AbortError'));
    }
    const controller = new AbortController();
    analyzeAbortRef.current = controller;
    const triageController = new AbortController();

    const l2EffectiveRequest = selectedMode === 'enhanced' && enableL2;
    const shouldIncludeComparison = selectedFamily === 'bm25' || selectedFamily === 'dense';
    const isHeavyRun = selectedFamily === 'hybrid' || selectedFamily === 'hyde' || l2EffectiveRequest;

    setTriagePreview(null);
    setPendingAnalysis({ startedAt: Date.now(), caseLength: trimmedCase.length, strategy: selectedStrategy, enableL2: l2EffectiveRequest, l2Model: selectedL2Model, topK: evidenceTopK });
    setLoading(true);
    setError('');
    setAuditPacket(null);
    setSignoffPacket(null);
    setActionMessage({
      tone: 'neutral',
      title: 'กำลังวิเคราะห์เคสและค้นหาแนวทาง',
      detail: `วิธีที่ร้องขอ ${selectedStrategy} · L2 ${l2EffectiveRequest ? selectedL2Model : 'ปิด'} · หลักฐาน Top ${evidenceTopK}`,
    });
    setHasSubmitted(true);

    if (isHeavyRun && runtimeStatus.status !== 'loading') {
      fetchJson('/analyze/triage', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          case_description: caseDescription,
          top_k: evidenceTopK,
          user_adjusted_spans: userAdjustedSpans,
        }),
        signal: triageController.signal,
      }, 15000)
        .then((triageData) => {
          if (analyzeAbortRef.current === controller && !controller.signal.aborted) {
            setTriagePreview(triageData);
          }
        })
        .catch(() => {});
    }

    try {
      const data = await fetchJson('/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          case_description: caseDescription,
          strategy: selectedStrategy,
          enable_l2: enableL2,
          llm_model: selectedL2Model,
          top_k: evidenceTopK,
          user_adjusted_spans: userAdjustedSpans,
          include_comparison: shouldIncludeComparison,
          include_evaluation_summary: false,
        }),
        signal: controller.signal,
      });
      if (analyzeAbortRef.current !== controller || controller.signal.aborted) return;
      triageController.abort();
      setTriagePreview(null);
      setResult(data);
      setFindingReviewStates({});
      setReviewerNote('');
      setExpertOverrideAdded('');
      setExpertOverrideRejected('');
      setZeroFindingAcknowledged(false);
      setRuntimeStatus(data.runtime_status || runtimeStatus);
      setAnalyzedCase(trimmedCase);
      setAnalyzedUserAdjustedSpans(userAdjustedSpans);
      setAnalyzedStrategy(data.requested_strategy || selectedStrategy);
      setAnalyzedL2(enableL2);
      setAnalyzedL2Model(data.model_provenance?.selected_l2_model || selectedL2Model);
      setAnalyzedTopK(data.top_k || evidenceTopK);
      setActionMessage({
        tone: isDegradedAnalysis(data) || data.runtime_status?.status === 'degraded' ? 'warning' : 'live',
        title: 'วิเคราะห์เคสเสร็จแล้ว',
        detail: `เคส ${data.case_id} · วิธีที่ใช้จริง ${data.effective_strategy || data.requested_strategy} · L2 ${data.model_provenance?.effective_l2_model || 'ไม่ได้เรียก'} · พบ ${data.problems?.length || 0} ประเด็น · หลักฐาน ${data.retrieved_docs_count || 0} รายการ${data.effective_strategy && data.requested_strategy !== data.effective_strategy ? ` · เปลี่ยนจาก ${data.requested_strategy} เนื่องจากข้อจำกัด runtime` : ''}`,
      });
      navigateWorkspace('analysis');
    } catch (err) {
      triageController.abort();
      if (analyzeAbortRef.current !== controller || controller.signal.aborted) {
        return;
      }
      console.error(err);
      const runtimePayload = err.payload?.detail?.runtime_status;
      if (runtimePayload) setRuntimeStatus(runtimePayload);
      setResult(null);
      setTriagePreview(null);
      setFindingReviewStates({});
      setAnalyzedCase('');
      setAnalyzedUserAdjustedSpans([]);
      setError(err.name === 'AbortError' || err.name === 'TimeoutError'
        ? 'API ใช้เวลานานเกินกำหนด กรุณาดู Runtime Status ว่าโมเดล/index พร้อมหรือไม่'
        : `เชื่อมต่อ/ประมวลผล API ไม่สำเร็จ: ${err.message}`);
    } finally {
      triageController.abort();
      if (analyzeAbortRef.current === controller) {
        setLoading(false);
      }
    }
  };

  const adoptTriagePreview = (preview) => {
    if (!preview) return;
    cancelPairedComparison();
    if (analyzeAbortRef.current) {
      analyzeAbortRef.current.abort(new DOMException('Adopted Stage 1 triage result', 'AbortError'));
      analyzeAbortRef.current = null;
    }
    setSelectedFamily('bm25');
    setSelectedMode('enhanced');
    setEnableL2(false);
    setResult(preview);
    setAuditPacket(null);
    setSignoffPacket(null);
    setTriagePreview(null);
    setFindingReviewStates({});
    setReviewerNote('');
    setExpertOverrideAdded('');
    setExpertOverrideRejected('');
    setZeroFindingAcknowledged(false);
    if (preview.runtime_status) setRuntimeStatus(preview.runtime_status);
    setAnalyzedCase(caseDescription.trim());
    setAnalyzedUserAdjustedSpans(userAdjustedSpans);
    setAnalyzedStrategy(preview.effective_strategy || 'h2l-bm25');
    setAnalyzedL2(false);
    setAnalyzedL2Model(selectedL2Model);
    setAnalyzedTopK(preview.top_k || evidenceTopK);
    setLoading(false);
    setError('');
    setActionMessage({
      tone: preview.runtime_status?.status === 'degraded' ? 'warning' : 'live',
      title: 'นำผลคัดกรองด่วนจริง Stage 1 (L1 + H2L-BM25) มาใช้แล้ว',
      detail: `เคส ${preview.case_id} · ประมวลผลจริงใน ${formatDurationMs(preview.phase_timings_ms?.total)} · พบ ${preview.problems?.length || 0} ประเด็น · หลักฐาน ${preview.retrieved_docs_count || 0} รายการ`,
    });
  };

  const runPairedComparisonForCurrentCase = async () => {
    if (!hasMatchingAnalysis || loading || comparisonLoading || auditLoading || finalizeLoading) return;
    const sourceAnalysis = analyzeAbortRef.current;
    setComparisonLoading(true);
    await comparisonRequests.run((signal) => fetchJson('/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        case_description: caseDescription,
        strategy: selectedStrategy,
        enable_l2: enableL2,
        llm_model: selectedL2Model,
        top_k: evidenceTopK,
        user_adjusted_spans: userAdjustedSpans,
        include_comparison: true,
        include_evaluation_summary: false,
      }),
      signal,
    }), {
      onSuccess: (data) => {
        if (analyzeAbortRef.current !== sourceAnalysis) return;
        setResult(data);
        setAuditPacket(null);
        setSignoffPacket(null);
        setFindingReviewStates({});
        setReviewerNote('');
        setExpertOverrideAdded('');
        setExpertOverrideRejected('');
        setZeroFindingAcknowledged(false);
        setAnalyzedCase(caseDescription.trim());
        setAnalyzedUserAdjustedSpans(userAdjustedSpans);
        setAnalyzedStrategy(data.requested_strategy || selectedStrategy);
        setAnalyzedL2(enableL2);
        setAnalyzedL2Model(data.model_provenance?.selected_l2_model || selectedL2Model);
        setAnalyzedTopK(data.top_k || evidenceTopK);
        if (data.runtime_status) setRuntimeStatus(data.runtime_status);
        setActionMessage({
          tone: 'live',
          title: 'รันคู่เทียบ Baseline vs H2L จริงเสร็จแล้ว',
          detail: `เปรียบเทียบ ${data.case_comparison?.baseline_strategy || 'Baseline'} กับ ${data.case_comparison?.enhanced_strategy || selectedStrategy} บนเคสนี้เรียบร้อย`,
        });
      },
      onError: (err) => {
        setActionMessage({
          tone: 'error',
          title: 'รันคู่เทียบเฉพาะเคสไม่สำเร็จ',
          detail: err.message,
        });
      },
      onSettled: () => setComparisonLoading(false),
    });
  };

  const handleCaseDescriptionChange = (event) => {
    cancelPairedComparison();
    const nextValue = event.target.value;
    const hadAnchors = userAdjustedSpans.length > 0;
    setCaseDescription(event.target.value);
    setPendingAnchorSpan(null);
    if (hadAnchors) setUserAdjustedSpans([]);
    setError('');
    if (result && nextValue.trim() !== analyzedCase) {
      setActionMessage({
        tone: 'neutral',
        title: 'ข้อความเคสเปลี่ยนแล้ว',
        detail: hadAnchors
          ? 'ข้อความเคสเปลี่ยนแล้ว จึงล้างตำแหน่งคำสำคัญเดิมเพื่อป้องกันตำแหน่งคลาดเคลื่อน กรุณาวิเคราะห์ใหม่'
          : 'ผลเดิมถูกพักไว้ กรุณาวิเคราะห์เคสปัจจุบันใหม่ก่อนทบทวนหรือส่งผล',
      });
    }
  };

  const handleCaseSelection = (event) => {
    const start = Number(event.target.selectionStart || 0);
    const end = Number(event.target.selectionEnd || 0);
    if (end <= start) {
      setPendingAnchorSpan(null);
      return;
    }
    const text = event.target.value.slice(start, end);
    if (!text.trim()) {
      setPendingAnchorSpan(null);
      return;
    }
    setPendingAnchorSpan({
      start,
      end,
      text,
      keyword: text,
      scope: 'match',
      position_source: 'user_adjusted',
      user_adjusted: true,
    });
  };

  const addPendingAnchorSpan = () => {
    if (!pendingAnchorSpan) return;
    cancelPairedComparison();
    setUserAdjustedSpans((current) => {
      const alreadyExists = current.some((span) => span.start === pendingAnchorSpan.start && span.end === pendingAnchorSpan.end);
      if (alreadyExists) return current;
      return [...current, pendingAnchorSpan].sort((left, right) => left.start - right.start || left.end - right.end);
    });
    if (result) {
      setActionMessage({
        tone: 'neutral',
        title: 'เพิ่ม anchor position แล้ว',
        detail: 'ตำแหน่งที่เลือกจะถูกใช้ในการวิเคราะห์รอบถัดไป กรุณาวิเคราะห์ใหม่เพื่ออัปเดตผล',
      });
    }
  };

  const removeUserAdjustedSpan = (start, end) => {
    cancelPairedComparison();
    setUserAdjustedSpans((current) => current.filter((span) => span.start !== start || span.end !== end));
    if (result) {
      setActionMessage({
        tone: 'neutral',
        title: 'ลบ anchor position แล้ว',
        detail: 'ผลปัจจุบันยังอ้างตำแหน่งเดิมอยู่ กดวิเคราะห์เคสอีกครั้งเพื่อประเมินตามตำแหน่งล่าสุด',
      });
    }
  };

  const clearUserAdjustedSpans = () => {
    cancelPairedComparison();
    setUserAdjustedSpans([]);
    setPendingAnchorSpan(null);
    if (result) {
      setActionMessage({
        tone: 'neutral',
        title: 'ล้าง anchor position แล้ว',
        detail: 'ผลปัจจุบันยังอ้างตำแหน่งเดิมอยู่ กดวิเคราะห์เคสอีกครั้งเพื่อประเมินโดยไม่ใช้ตำแหน่งที่กำหนดเอง',
      });
    }
  };

  const verifyDataset = async () => {
    setError('');
    setActionMessage({ tone: 'neutral', title: 'กำลังตรวจสอบระบบ', detail: 'กำลังอ่านสถานะ API, runtime และข้อมูลประเมิน…' });
    try {
      const [health, runtime, thesis, evaluation] = await Promise.all([fetchJson('/health', {}, 15000), fetchJson('/runtime/status', {}, 15000), fetchJson('/thesis/status', {}, 20000), refreshEvaluationSummary()]);
      setRuntimeStatus(runtime);
      setThesisStatus(thesis);
      setActionMessage({
        tone: evaluation?.data_sources?.freshness?.needs_review ? 'warning' : thesis.status === 'ready' ? 'live' : thesis.status === 'degraded' ? 'warning' : 'neutral',
        title: 'ตรวจสอบสถานะระบบแล้ว',
        detail: `api=${health.status}; runtime=${runtime.status}; thesis=${thesis.status}; checks=${(thesis.checks || []).filter((check) => check.status === 'ready').length}/${(thesis.checks || []).length}; performance=${evaluation?.data_sources?.freshness?.needs_review ? 'needs review' : 'current'}; l2_ready=${String(runtime.l2_ready)}`,
      });
    } catch (err) {
      setActionMessage({ tone: 'error', title: 'ตรวจสอบระบบไม่สำเร็จ', detail: `${err.message} กรุณาตรวจสอบ backend แล้วลองอีกครั้ง` });
    }
  };

  const invalidateSubmittedReview = () => {
    if (!signoffPacket) return;
    setSignoffPacket(null);
    setActionMessage({
      tone: 'neutral',
      title: 'แก้ไขข้อมูลการทบทวนแล้ว',
      detail: 'ฉบับที่ส่งก่อนหน้าถูกเก็บไว้ แต่หน้าจอนี้กลับมาเป็นฉบับร่าง กรุณาตรวจสอบและส่งใหม่เมื่อพร้อม',
    });
  };

  const updateFindingReviewState = (code, state) => {
    setFindingReviewStates((current) => ({ ...current, [code]: state }));
    invalidateSubmittedReview();
  };

  const updateReviewerNote = (value) => {
    setReviewerNote(value);
    invalidateSubmittedReview();
  };

  const updateExpertOverrideAdded = (value) => {
    setExpertOverrideAdded(value);
    invalidateSubmittedReview();
  };

  const updateExpertOverrideRejected = (value) => {
    setExpertOverrideRejected(value);
    invalidateSubmittedReview();
  };

  const updateZeroFindingAcknowledged = (value) => {
    setZeroFindingAcknowledged(value);
    invalidateSubmittedReview();
  };

  const requestSecondaryAudit = async () => {
    if (comparisonLoading) return;
    if (isPublicPreview) {
      setActionMessage({ tone: 'warning', title: 'โหมดสาธิตภายนอก', detail: 'การจัดเตรียม audit packet ถูกปิดในโหมดสาธิตภายนอก' });
      return;
    }
    if (!hasMatchingAnalysis) {
      setActionMessage({ tone: 'warning', title: 'ผลเคสไม่ตรงกับการตั้งค่าปัจจุบัน', detail: 'กรุณาวิเคราะห์เคสอีกครั้งก่อนจัดเตรียมข้อมูลสำหรับทบทวนซ้ำ' });
      return;
    }
    setAuditLoading(true);
    try {
      const packet = await fetchJson('/audit/prepare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ case_id: result.case_id }),
      });
      setAuditPacket(packet);
      setActionMessage({ tone: 'live', title: 'จัดเตรียมข้อมูลสำหรับทบทวนซ้ำแล้ว', detail: `Audit ${packet.audit_id} · หลักฐาน ${(packet.evidence_docs || []).length} รายการ · รายการที่ระบบไม่นำไปใช้ ${(packet.rejected_candidates || []).length}` });
    } catch (err) {
      setActionMessage({ tone: 'error', title: 'จัดเตรียมข้อมูลทบทวนไม่สำเร็จ', detail: err.message });
    } finally {
      setAuditLoading(false);
    }
  };

  const finalizeCase = async () => {
    if (comparisonLoading) return;
    if (isPublicPreview) {
      setActionMessage({ tone: 'warning', title: 'โหมดสาธิตภายนอก', detail: 'การส่งผลเพื่อให้ผู้เชี่ยวชาญทบทวนถูกปิดในโหมดสาธิตภายนอก' });
      return;
    }
    if (!hasMatchingAnalysis) {
      setActionMessage({ tone: 'warning', title: 'ยังส่งผลเพื่อทบทวนไม่ได้', detail: 'ข้อความเคสหรือการตั้งค่าถูกเปลี่ยน กรุณาวิเคราะห์ใหม่ก่อนส่งผล' });
      return;
    }
    const unresolvedFindings = (result.problems || []).filter((problem) => !findingReviewStates[problem.code]);
    if (unresolvedFindings.length) {
      setActionMessage({ tone: 'warning', title: 'ยังทบทวนประเด็นไม่ครบ', detail: `กรุณาระบุสถานะของ ${unresolvedFindings.map((problem) => problem.code).join(', ')} ก่อนส่งผล` });
      return;
    }
    if (!(result.problems || []).length && !zeroFindingAcknowledged) {
      setActionMessage({ tone: 'warning', title: 'ต้องยืนยันการตรวจข้อมูลต้นฉบับ', detail: 'ระบบไม่พบ finding จากข้อความที่ให้ กรุณาตรวจบริบทความปลอดภัยและยืนยันก่อนส่งผล' });
      return;
    }
    setFinalizeLoading(true);
    try {
      const normalizeCodes = (value) => [...new Set(value.split(',').map((code) => code.trim()).filter(Boolean))];
      const addedList = normalizeCodes(expertOverrideAdded);
      const reviewExcludedCodes = (result.problems || [])
        .filter((problem) => findingReviewStates[problem.code] === 'excluded')
        .map((problem) => problem.code);
      const rejectedList = [...new Set([...normalizeCodes(expertOverrideRejected), ...reviewExcludedCodes])];
      const invalidCodes = [...addedList, ...rejectedList].filter((code) => !/^[A-Za-z0-9._-]+$/.test(code));
      if (invalidCodes.length) throw new Error(`รูปแบบรหัสไม่ถูกต้อง: ${invalidCodes.join(', ')}`);
      const rejectedSet = new Set(rejectedList);
      const conflictingCodes = addedList.filter((code) => rejectedSet.has(code));
      if (conflictingCodes.length) throw new Error(`รหัสเดียวกันอยู่ทั้งรายการเพิ่มและไม่นำไปใช้: ${conflictingCodes.join(', ')}`);
      const selectedFindings = (result.problems || []).map((problem) => problem.code).filter((code) => !rejectedSet.has(code));

      const packet = await fetchJson('/case/finalize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          case_id: result.case_id,
          reviewer_note: reviewerNote,
          selected_findings: selectedFindings,
          finding_review_states: findingReviewStates,
          zero_finding_acknowledged: zeroFindingAcknowledged,
          expert_override_added: addedList,
          expert_override_rejected: rejectedList,
          final_status: 'Ready for Human Review',
        }),
      });
      setSignoffPacket(packet);
      setActionMessage({ tone: 'live', title: 'ส่งเคสเพื่อให้ผู้เชี่ยวชาญทบทวนแล้ว', detail: `เคส ${packet.case_id} · checklist ${(packet.checklist || []).filter((item) => item.done).length}/${(packet.checklist || []).length}` });
    } catch (err) {
      setActionMessage({ tone: 'error', title: 'ส่งเคสเพื่อทบทวนไม่สำเร็จ', detail: err.message });
    } finally {
      setFinalizeLoading(false);
    }
  };

  const loadSampleCase = () => {
    cancelPairedComparison();
    setCaseDescription(SAMPLE_CASE);
    setPendingAnchorSpan(null);
    setUserAdjustedSpans([]);
    setError('');
    if (result) {
      setActionMessage({ tone: 'neutral', title: 'โหลดเคสตัวอย่างแล้ว', detail: 'กรุณาวิเคราะห์ใหม่เพื่อสร้างผลที่ตรงกับข้อความตัวอย่าง' });
    }
  };

  const isCaseDirty = Boolean(result && !hasMatchingAnalysis);
  const hasFreshResult = Boolean(result && !isCaseDirty);
  const hasDegradedResult = hasFreshResult && isDegradedAnalysis(result);
  const reviewSummary = (result?.problems || []).reduce((summary, problem) => {
    const state = findingReviewStates[problem.code];
    if (state === 'accepted' || state === 'review' || state === 'excluded') summary[state] += 1;
    else summary.pending += 1;
    summary.total += 1;
    return summary;
  }, { accepted: 0, review: 0, excluded: 0, pending: 0, total: 0 });
  const displayResult = isCaseDirty ? { ...emptyResult, status: 'stale', case_description: analyzedCase || '' } : result || emptyResult;
  const dataTone = loading
    ? 'neutral'
    : !isCaseDirty && result
      ? hasDegradedResult ? 'warning' : 'live'
      : error || runtimeStatus.status === 'error'
        ? 'error'
        : runtimeStatus.status === 'degraded'
          ? 'warning'
          : 'neutral';
  const dataLabel = loading
    ? 'กำลังวิเคราะห์'
    : isCaseDirty
      ? 'ต้องวิเคราะห์ใหม่'
      : result
        ? hasDegradedResult ? 'ผลมีข้อจำกัด · ต้องทบทวน' : 'มีผลเคสปัจจุบัน'
        : error
          ? 'เกิดข้อผิดพลาด'
          : runtimeStatus.status === 'error'
            ? 'ระบบไม่พร้อม'
            : runtimeStatus.status === 'loading'
              ? 'กำลังเตรียมระบบ'
              : runtimeStatus.status === 'degraded'
                ? 'ระบบจำกัด'
                : hasSubmitted
                  ? 'รอผล'
                  : 'ยังไม่ได้ประเมิน';
  const selectedL2Unavailable = selectedMode === 'enhanced' && enableL2 && selectedL2Option?.available === false;
  const analyzeDisabled = loading || !caseDescription.trim() || selectedStrategyUnavailable || selectedL2Unavailable || runtimeStatus.status === 'loading' || runtimeStatus.status === 'error';

  const runtimeHint = useMemo(() => {
    if (selectedStrategyUnavailable) return `วิธี ${selectedStrategy} ไม่พร้อมใน runtime ปัจจุบัน กรุณาเลือกวิธีอื่น`;
    if (selectedL2Unavailable) return `โมเดล ${selectedL2Model} ไม่พร้อมใน local runtime กรุณาเลือกโมเดลอื่น`;
    if (runtimeStatus.status === 'loading') return 'กำลังโหลดโมเดลและดัชนีเอกสาร';
    if (runtimeStatus.status === 'degraded') return 'ระบบจะใช้เฉพาะองค์ประกอบที่พร้อม และระบุวิธีที่ใช้จริงในผลลัพธ์';
    if (runtimeStatus.status === 'ready') return 'พร้อมวิเคราะห์เคสและค้นหาแนวทางจากเอกสารจริง';
    return 'กรุณาตรวจสอบการเชื่อมต่อ backend';
  }, [runtimeStatus.status, selectedL2Model, selectedL2Unavailable, selectedStrategy, selectedStrategyUnavailable]);

  return (
    <ClinicalShell
      activeTab={activeWorkspace}
      caseStatusLabel={dataLabel}
      caseStatusTone={dataTone}
      headerExtras={<UserMenu />}
      navItems={navItems}
      onNavigate={navigateWorkspace}
      onToggleTheme={() => setTheme((current) => (current === 'dark' ? 'light' : 'dark'))}
      onVerifyRuntime={verifyDataset}
      runtimeStatus={runtimeStatus}
      theme={theme}
    >
      {isPublicPreview && (
        <section className="mb-5 flex flex-wrap items-start justify-between gap-3 rounded-lg bg-amber-50 p-4 text-amber-950 dark:bg-amber-950/40 dark:text-amber-100">
          <div className="flex min-w-0 gap-3">
            <span aria-hidden="true" className="material-symbols-outlined shrink-0 text-[21px]">public</span>
            <div>
              <h2 className="text-sm font-semibold">โหมดสาธิตผ่านลิงก์ภายนอก</h2>
              <p className="mt-1 text-sm leading-relaxed">การวิเคราะห์ยังใช้งานได้เพื่อการสาธิต แต่ audit packet และการส่งเคสเพื่อทบทวนถูกปิด กรุณาอย่าป้อนข้อมูลระบุตัวบุคคลจริง</p>
            </div>
          </div>
          <StatusBadge label={publicHostname || publicOrigin} tone="warning" />
        </section>
      )}

      {runtimeStatus.status !== 'ready' && <RuntimeBanner runtimeStatus={runtimeStatus} onRefresh={verifyDataset} />}

      {error && (
        <section className="mb-5 flex items-start justify-between gap-3 rounded-lg bg-red-50 p-4 text-red-900 dark:bg-red-950/50 dark:text-red-100" role="alert">
          <div className="flex min-w-0 gap-3">
            <span aria-hidden="true" className="material-symbols-outlined shrink-0 text-[21px]">error</span>
            <div>
              <h2 className="text-sm font-semibold">ไม่สามารถดำเนินการได้</h2>
              <p className="mt-1 text-sm leading-relaxed">{error}</p>
            </div>
          </div>
          <button aria-label="ปิดข้อความผิดพลาด" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg hover:bg-red-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-600 dark:hover:bg-red-900/50" onClick={() => setError('')} type="button">
            <span aria-hidden="true" className="material-symbols-outlined">close</span>
          </button>
        </section>
      )}

      {actionMessage && (
        <section
          aria-live="polite"
          className={`mb-5 flex items-start justify-between gap-3 rounded-lg p-4 ${actionMessage.tone === 'error' ? 'bg-red-50 text-red-900 dark:bg-red-950/50 dark:text-red-100' : actionMessage.tone === 'live' ? 'bg-emerald-50 text-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-100' : actionMessage.tone === 'warning' ? 'bg-amber-50 text-amber-950 dark:bg-amber-950/40 dark:text-amber-100' : 'bg-slate-100 text-on-surface dark:bg-slate-800'}`}
        >
          <div className="flex min-w-0 gap-3">
            <span aria-hidden="true" className="material-symbols-outlined shrink-0 text-[21px]">{actionMessage.tone === 'error' ? 'error' : actionMessage.tone === 'live' ? 'check_circle' : 'info'}</span>
            <div className="min-w-0">
              <h2 className="text-sm font-semibold">{actionMessage.title}</h2>
              <p className="mt-1 break-words text-sm leading-relaxed">{actionMessage.detail}</p>
            </div>
          </div>
          <button aria-label="ปิดข้อความสถานะ" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg hover:bg-black/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:hover:bg-white/10" onClick={() => setActionMessage(null)} type="button">
            <span aria-hidden="true" className="material-symbols-outlined">close</span>
          </button>
        </section>
      )}

      {activeWorkspace === 'analysis' && (
        <div>
          <header className="workspace-page-heading relative overflow-hidden rounded-2xl border border-slate-200/80 bg-white/90 p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/75 sm:p-6">
            <AnimatedGridPattern />
            <div className="relative z-10">
              <BlurFade delay={0.02} duration={0.24}>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="workspace-eyebrow">SOCIAL WORK CLINICAL LAB · H2L</span>
                  <span className="rounded-full bg-teal-50 px-2.5 py-1 text-[11px] font-semibold text-teal-800 dark:bg-teal-950/50 dark:text-teal-200">
                    ประมวลผลจริง 4 ขั้นตอน · ทบทวนโดยวิชาชีพ
                  </span>
                </div>
                <h1>ประเมินเคสสังคมสงเคราะห์ทางคลินิก</h1>
                <p>ปฏิบัติงานตามขั้นตอน Social Lab จากรับเรื่อง คัดกรองประเด็นและบริบทปฏิเสธ เชื่อมโยงกฎหมาย/แผนบริการ ไปจนถึงการทบทวนโดยนักสังคมสงเคราะห์</p>
              </BlurFade>
              <LabProtocolStepper
                docsCount={displayResult.retrieved_docs_count ?? (displayResult.retrieved_docs || []).length}
                filteredCount={(displayResult.filtered_out || []).length}
                hasCaseText={Boolean(caseDescription.trim())}
                hasFreshResult={hasFreshResult}
                loading={loading}
                onJumpToStation={(stationId) => document.getElementById(stationId)?.scrollIntoView({ behavior: 'smooth', block: 'start' })}
                problemsCount={(displayResult.problems || []).length}
                reviewedCount={reviewSummary.total - reviewSummary.pending}
                zeroAcknowledged={zeroFindingAcknowledged}
              />
            </div>
          </header>
          <section className="workspace-case-editor mb-6" id="station-intake" aria-labelledby="workspace-editor-title">
            <div className="workspace-editor-heading">
              <div><span className="material-symbols-outlined" aria-hidden="true">edit_note</span><strong id="workspace-editor-title">ขั้นตอนที่ 01 · บันทึกเคสเพื่อเริ่มการวิเคราะห์</strong></div>
              <div className="flex flex-wrap gap-2">
                <StatusBadge label={hasFreshResult ? `เคส ${result.case_id}` : 'ยังไม่ได้ประเมิน'} tone={hasFreshResult ? 'live' : 'neutral'} />
                {hasFreshResult && (displayResult.problems || []).length > 0 && displayResult.severity_level && displayResult.severity_level !== 'NOT_ASSESSED' && (
                  <StatusBadge label={`ระดับรหัส taxonomy ${displayResult.severity_level}`} tone="neutral" />
                )}
              </div>
            </div>

            <div className="mt-5">
              <label className="block text-sm font-semibold text-on-surface" htmlFor="case-description">รายละเอียดสถานการณ์และบริบทสุขภาพ <span className="text-red-600">*</span></label>
              <textarea
                aria-describedby="case-description-help"
                aria-required="true"
                autoComplete="off"
                className="mt-2 min-h-36 w-full resize-y rounded-lg border border-slate-300 bg-white p-4 text-base leading-relaxed text-on-surface placeholder:text-slate-400 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20 dark:border-slate-700 dark:bg-slate-950"
                id="case-description"
                name="case-description"
                onChange={handleCaseDescriptionChange}
                onSelect={handleCaseSelection}
                placeholder="ระบุสถานการณ์ ความสัมพันธ์ สภาพครอบครัว ปัจจัยสุขภาพ ความเสี่ยง และสิ่งสนับสนุนที่เกี่ยวข้อง"
                value={caseDescription}
              />
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-on-surface-variant" id="case-description-help">
                <span className="flex items-center gap-1.5"><span aria-hidden="true" className="material-symbols-outlined text-[17px] text-teal-700 dark:text-teal-300">shield_person</span>หลีกเลี่ยงชื่อ เลขประจำตัว ที่อยู่ หรือข้อมูลที่ระบุตัวบุคคลได้</span>
                <span className="workspace-character-count">{new Intl.NumberFormat('th-TH').format(caseDescription.length)} ตัวอักษร</span>
                <button className="min-h-11 rounded-lg px-3 py-2 text-xs font-semibold text-teal-700 transition-colors hover:bg-teal-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-teal-300 dark:hover:bg-teal-950/40" onClick={loadSampleCase} type="button">โหลดเคสตัวอย่าง</button>
              </div>
            </div>

            <LabExecutionModePicker
              disabled={loading}
              enableL2={enableL2}
              evaluationSummary={evaluationSummary}
              onSelectPreset={(preset) => {
                cancelPairedComparison();
                setSelectedFamily(preset.family);
                setSelectedMode(preset.mode);
                setEnableL2(preset.l2);
                if (result) {
                  setActionMessage({
                    tone: 'neutral',
                    title: `เลือกโหมด "${preset.title}" แล้ว`,
                    detail: 'กรุณากดวิเคราะห์เคสอีกครั้งเพื่อให้ผลลัพธ์ตรงกับการตั้งค่าปัจจุบัน',
                  });
                }
              }}
              selectedFamily={selectedFamily}
              selectedMode={selectedMode}
              strategyOptions={runtimeStatus?.strategy_options}
            />

            <details className="workspace-settings clinical-details mt-4">
              <summary className="flex min-h-14 items-center justify-between gap-3 px-4 py-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-teal-600">
                <span className="flex min-w-0 items-center gap-3">
                  <span aria-hidden="true" className="material-symbols-outlined text-[21px] text-slate-500">tune</span>
                  <span className="min-w-0">
                    <span className="block text-sm font-semibold text-on-surface">การตั้งค่าการวิเคราะห์ขั้นสูง</span>
                    <span className="mt-0.5 block truncate text-xs text-on-surface-variant">{selectedStrategy} · L2 {selectedMode === 'enhanced' && enableL2 ? selectedL2Model : 'ปิด'} · Top {evidenceTopK} · ตำแหน่งคำสำคัญ {userAdjustedSpans.length}</span>
                  </span>
                </span>
                <span aria-hidden="true" className="details-chevron material-symbols-outlined text-on-surface-variant transition-transform">expand_more</span>
              </summary>
              <div className="space-y-4 border-t border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-950/30">
                <section className="rounded-lg bg-white p-4 dark:bg-slate-900/70">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h2 className="text-sm font-semibold text-on-surface">ตำแหน่งคำหรือวลีสำคัญ</h2>
                      <p className="mt-1 text-xs leading-relaxed text-on-surface-variant">เลือกข้อความในช่องเคส แล้วบันทึกตำแหน่งเมื่อคำเดียวกันปรากฏหลายครั้ง</p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge label={`${userAdjustedSpans.length} ตำแหน่ง`} tone={userAdjustedSpans.length ? 'live' : 'neutral'} />
                      <button className="min-h-11 rounded-lg bg-teal-600 px-3 py-2 text-sm font-semibold text-white disabled:bg-slate-300 dark:disabled:bg-slate-700" disabled={!pendingAnchorSpan || loading} onClick={addPendingAnchorSpan} type="button">บันทึกช่วงที่เลือก</button>
                      <button className="min-h-11 rounded-lg bg-slate-100 px-3 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-200 disabled:opacity-50 dark:bg-slate-800 dark:text-slate-200" disabled={!userAdjustedSpans.length || loading} onClick={clearUserAdjustedSpans} type="button">ล้างทั้งหมด</button>
                    </div>
                  </div>
                  {pendingAnchorSpan && (
                    <div className="mt-3 rounded-lg bg-teal-50 p-3 text-sm text-teal-950 dark:bg-teal-950/40 dark:text-teal-100">ช่วงที่เลือก: {pendingAnchorSpan.start}–{pendingAnchorSpan.end} · “{pendingAnchorSpan.text}”</div>
                  )}
                  {userAdjustedSpans.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {userAdjustedSpans.map((span) => (
                        <button aria-label={`ลบตำแหน่ง ${span.text}`} className="inline-flex min-h-11 max-w-full items-center gap-2 rounded-full bg-teal-100 px-3 py-2 text-xs font-semibold text-teal-950 transition-colors hover:bg-teal-200 dark:bg-teal-950/50 dark:text-teal-100" key={`${span.start}-${span.end}-${span.text}`} onClick={() => removeUserAdjustedSpan(span.start, span.end)} type="button">
                          <span className="tabular-nums">{span.start}–{span.end}</span>
                          <span className="max-w-[220px] truncate">“{span.text}”</span>
                          <span aria-hidden="true" className="material-symbols-outlined text-[17px]">close</span>
                        </button>
                      ))}
                    </div>
                  )}
                </section>

                <StrategySelector
                  disabled={loading}
                  enableL2={enableL2}
                  pairs={strategyPairs}
                  selectedFamily={selectedFamily}
                  selectedMode={selectedMode}
                  selectedStrategy={selectedStrategy}
                  setEnableL2={(enabled) => {
                    cancelPairedComparison();
                    setEnableL2(enabled);
                  }}
                  setSelectedFamily={(family) => {
                    cancelPairedComparison();
                    setSelectedFamily(family);
                    if (result) setActionMessage({ tone: 'neutral', title: 'เปลี่ยนวิธีค้นคืนข้อมูลแล้ว', detail: 'กรุณาวิเคราะห์เคสใหม่ก่อนทบทวนหรือส่งผล' });
                  }}
                  setSelectedMode={(mode) => {
                    cancelPairedComparison();
                    setSelectedMode(mode);
                    if (result) setActionMessage({ tone: 'neutral', title: 'เปลี่ยนระดับการประมวลผลแล้ว', detail: 'กรุณาวิเคราะห์เคสใหม่ก่อนทบทวนหรือส่งผล' });
                  }}
                  strategyOptions={runtimeStatus?.strategy_options}
                />
                <L2ModelSelector
                  disabled={loading || selectedMode === 'baseline'}
                  enabled={enableL2 && selectedMode !== 'baseline'}
                  modelOptions={l2ModelOptions}
                  onChange={(model) => {
                    cancelPairedComparison();
                    setSelectedL2Model(model);
                    if (result) setActionMessage({ tone: 'neutral', title: 'เปลี่ยนโมเดลอ่านบริบทแล้ว', detail: 'กรุณาวิเคราะห์เคสใหม่ก่อนทบทวนหรือส่งผล' });
                  }}
                  value={selectedL2Model}
                />
                <DocScalingSelector
                  disabled={loading}
                  onChange={(topK) => {
                    cancelPairedComparison();
                    setEvidenceTopK(topK);
                    if (result) setActionMessage({ tone: 'neutral', title: 'เปลี่ยนจำนวนหลักฐานแล้ว', detail: `กรุณาวิเคราะห์ใหม่เพื่อใช้ Top ${topK} กับเคสปัจจุบัน` });
                  }}
                  value={evidenceTopK}
                />
              </div>
            </details>

            <div className="workspace-submit-row">
              <p><span className={`workspace-status-dot ${runtimeStatus.status}`} aria-hidden="true" />{runtimeHint}</p>
              <button aria-busy={loading} className="workspace-primary-action" disabled={analyzeDisabled} onClick={analyzeCase} type="button">
                {loading ? 'กำลังวิเคราะห์เคส…' : isCaseDirty ? 'วิเคราะห์เคสที่แก้ไขแล้ว' : 'วิเคราะห์เคสและค้นหาแนวทาง'}
                <span className="material-symbols-outlined" aria-hidden="true">{loading ? 'hourglass_top' : 'arrow_forward'}</span>
              </button>
            </div>
          </section>

          {loading && pendingAnalysis && (
            <ProcessingCasePanel
              onAdoptTriage={adoptTriagePreview}
              request={pendingAnalysis}
              runtimeStatus={runtimeStatus}
              triagePreview={triagePreview}
            />
          )}

          {hasDegradedResult && !loading && <section className="mb-5 rounded-xl bg-amber-50 p-5 text-amber-950 dark:bg-amber-950/40 dark:text-amber-100" role="status" aria-label="ข้อจำกัดของผลการวิเคราะห์ครั้งนี้"><div className="flex items-start gap-3"><span className="material-symbols-outlined shrink-0" aria-hidden="true">info</span><div><h2 className="text-sm font-semibold">ผลการวิเคราะห์ครั้งนี้มีข้อจำกัด</h2><p className="mt-1 text-sm leading-relaxed">บางขั้นตอนประมวลผลไม่ครบหรือใช้วิธีสำรอง โปรดตรวจสอบวิธีที่ใช้จริงและหลักฐานก่อนนำผลไปใช้ แม้สถานะระบบโดยรวมจะพร้อมก็ตาม</p>{result.degradation_reason && <details className="mt-3"><summary className="text-xs font-semibold">ดูรายละเอียดจากระบบ</summary><p className="mt-2 break-words text-xs leading-relaxed">{result.degradation_reason}</p></details>}</div></div></section>}

          {isCaseDirty && !loading && (
            <section className="mb-5 flex items-start gap-3 rounded-lg bg-amber-50 p-4 text-amber-950 dark:bg-amber-950/40 dark:text-amber-100" role="status">
              <span aria-hidden="true" className="material-symbols-outlined text-[21px]">pending_actions</span>
              <div>
                <h2 className="text-sm font-semibold">ผลเดิมถูกพักไว้</h2>
                <p className="mt-1 text-sm">ข้อความเคสหรือการตั้งค่าถูกเปลี่ยน ระบบจะไม่ใช้ผลเก่าในการ audit หรือส่งเพื่อทบทวน</p>
              </div>
            </section>
          )}

          {hasFreshResult ? (
            <>
              <AnalysisTab
                comparisonLoading={comparisonLoading}
                displayResult={result}
                findingReviewStates={findingReviewStates}
                onFindingReviewChange={updateFindingReviewState}
                onRunPairedComparison={runPairedComparisonForCurrentCase}
                reviewDisabled={loading || comparisonLoading || auditLoading || finalizeLoading || isPublicPreview}
              />
              <AuditAndFinalizePanel
                auditLoading={auditLoading}
                auditPacket={auditPacket}
                disabled={loading || comparisonLoading || isCaseDirty}
                expertOverrideAdded={expertOverrideAdded}
                expertOverrideRejected={expertOverrideRejected}
                finalizeLoading={finalizeLoading}
                onPrepareAudit={requestSecondaryAudit}
                onSubmitReview={finalizeCase}
                publicPreview={isPublicPreview}
                reviewSummary={reviewSummary}
                reviewerNote={reviewerNote}
                setExpertOverrideAdded={updateExpertOverrideAdded}
                setExpertOverrideRejected={updateExpertOverrideRejected}
                setReviewerNote={updateReviewerNote}
                setZeroFindingAcknowledged={updateZeroFindingAcknowledged}
                signoffPacket={signoffPacket}
                zeroFindingAcknowledged={zeroFindingAcknowledged}
              />
              <footer className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 py-5 text-xs text-on-surface-variant dark:border-slate-800">
                <span>API {result.mode} · เวลาประมวลผล {formatNumber(result.execution_time, 3)} วินาที · runtime {runtimeStatus.status}</span>
                <span className="flex flex-wrap gap-2">
                  {(result.pii_redacted_count || 0) > 0 && <StatusBadge label={`ลดการระบุตัวบุคคล ${result.pii_redacted_count} จุด`} tone="live" />}
                  <StatusBadge label="Decision support · Human review required" tone="neutral" />
                </span>
              </footer>
            </>
          ) : !loading && (
            <WorkspaceEmptyState actionLabel={isCaseDirty ? 'วิเคราะห์เคสใหม่' : undefined} disabled={analyzeDisabled} icon={isCaseDirty ? 'pending_actions' : 'clinical_notes'} message={isCaseDirty ? 'ผลก่อนหน้าถูกพักไว้เพื่อป้องกันการใช้ข้อมูลที่ไม่ตรงกับข้อความหรือการตั้งค่าปัจจุบัน' : 'กรอกรายละเอียดเคสด้านบน ระบบจะแสดงประเด็นที่ควรทบทวน เครื่องมือประเมิน และหลักฐานที่เกี่ยวข้องโดยไม่สรุปแทนผู้ปฏิบัติงาน'} onAction={isCaseDirty ? analyzeCase : undefined} title={isCaseDirty ? 'ต้องวิเคราะห์เคสอีกครั้ง' : 'ยังไม่มีผลการประเมิน'} />
          )}
        </div>
      )}

      {activeWorkspace === 'explainability' && (
        <div className="page-enter">
          <section className="workspace-page-heading workspace-explain-heading">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <span className="workspace-eyebrow">EXPLAINABILITY WORKSPACE</span>
                <h1>เหตุผลและเส้นทางการประมวลผล</h1>
                <p>ตรวจสอบบริบทภาษา ลำดับการคัดกรอง และความสัมพันธ์ระหว่างเคสกับหลักฐาน</p>
              </div>
              <StatusBadge label={hasFreshResult ? `เคส ${result.case_id}` : 'ยังไม่มีผลเคส'} tone={hasFreshResult ? 'live' : 'neutral'} />
            </div>
            <div className="mt-5 grid grid-cols-1 gap-2 rounded-lg bg-slate-100 p-1 dark:bg-slate-800 sm:grid-cols-3" role="tablist" aria-label="มุมมองเหตุผลของระบบ">
              {explainabilityTabs.map((tab) => {
                const selected = activeTab === tab.id;
                return (
                  <button aria-selected={selected} aria-controls={`explain-panel-${tab.id}`} id={`explain-tab-${tab.id}`} tabIndex={selected ? 0 : -1} className={`flex min-h-11 items-center justify-center gap-2 rounded-md px-3 py-2 text-sm font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 ${selected ? 'bg-white text-teal-700 shadow-sm dark:bg-slate-700 dark:text-teal-200' : 'text-slate-500 hover:text-slate-950 dark:text-slate-400 dark:hover:text-white'}`} key={tab.id} onClick={() => navigateWorkspace(tab.id)} onKeyDown={(event) => {
                    const index = explainabilityTabs.findIndex((entry) => entry.id === tab.id);
                    const next = event.key === 'ArrowRight' ? (index + 1) % explainabilityTabs.length : event.key === 'ArrowLeft' ? (index + explainabilityTabs.length - 1) % explainabilityTabs.length : event.key === 'Home' ? 0 : event.key === 'End' ? explainabilityTabs.length - 1 : null;
                    if (next === null) return;
                    event.preventDefault();
                    navigateWorkspace(explainabilityTabs[next].id);
                    document.getElementById(`explain-tab-${explainabilityTabs[next].id}`)?.focus();
                  }} role="tab" type="button">
                    <span aria-hidden="true" className="material-symbols-outlined text-[19px]">{tab.icon}</span>
                    {tab.label}
                  </button>
                );
              })}
            </div>
          </section>

          {hasFreshResult ? (
            <div role="tabpanel" id={`explain-panel-${activeTab}`} aria-labelledby={`explain-tab-${activeTab}`}>
              {activeTab === 'keywords' && <KeywordsTab displayResult={result} />}
              {activeTab === 'pipeline' && <PipelineTab displayResult={result} runtimeStatus={runtimeStatus} />}
              {activeTab === 'vectors' && <VectorTab displayResult={result} />}
            </div>
          ) : (
            <WorkspaceEmptyState actionLabel="ไปที่หน้าทบทวนเคส" icon="manage_search" message="มุมมองนี้ต้องใช้ผลจากเคสปัจจุบัน เพื่อให้บริบทภาษา แผนที่หลักฐาน และลำดับการประมวลผลอ้างอิงข้อมูลชุดเดียวกัน" onAction={() => navigateWorkspace('analysis')} title="ยังไม่มีข้อมูลสำหรับอธิบายผล" />
          )}
        </div>
      )}

      {activeWorkspace === 'evaluation' && (
        <ResearchEvidence
          evaluationSummary={evaluationSummary}
          lastSyncedAt={evaluationLastSyncedAt}
          loadError={evaluationLoadError}
          onRefresh={refreshEvaluationSummary}
        />
      )}

      {['visualizations', 'case-visualizations'].includes(activeTab) && (
        <div className="page-enter">
          <Suspense fallback={<div className="workspace-chart-loading" role="status"><span className="material-symbols-outlined" aria-hidden="true">monitoring</span>กำลังเตรียมพื้นที่สำรวจข้อมูล…</div>}><VisualizationDashboard key={activeTab} scope={activeTab === 'case-visualizations' ? 'case' : 'overall'} result={hasFreshResult ? result : null} evaluationSummary={evaluationSummary} /></Suspense>
        </div>
      )}

    </ClinicalShell>
  );
}

// Auth-aware shell: shows the auth flow until the user signs in, then renders
// the full clinical workspace. Wraps everything in <AuthProvider> so context
// (session, login, logout) is available to both the auth pages and the
// header's <UserMenu />.
function AuthedShell() {
  const { isAuthenticated, loading } = useAuth();
  const [, setAuthTick] = useState(0);

  // Re-render the workspace once authenticated so theme/localStorage changes
  // from the auth pages (e.g. dark mode selection) take effect immediately.
  if (loading) {
    return (
      <div className="flex min-h-dvh items-center justify-center bg-background text-on-surface">
        <div className="flex items-center gap-3 text-sm font-semibold text-on-surface-variant">
          <span aria-hidden="true" className="material-symbols-outlined text-[22px] animate-spin">progress_activity</span>
          กำลังเตรียมระบบ...
        </div>
      </div>
    );
  }
  if (!isAuthenticated) {
    return <AuthRouter onAuthenticated={() => setAuthTick((tick) => tick + 1)} />;
  }
  return <App />;
}

export default function Root() {
  return (
    <AuthProvider>
      <AuthedShell />
    </AuthProvider>
  );
}
