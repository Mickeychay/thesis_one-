// Type definitions for visualization data structures

export interface SystemInfo {
  id: string;
  name: string;
  color: string;
  order: number;
}

export interface ThresholdBand {
  value: number;
  label: string;
  color: string;
}

export interface SystemScore {
  systemId: string;
  mean: number;
  ci95Lower: number;
  ci95Upper: number;
  perCaseScores?: number[];
  significance: string | null; // '***', '**', '*', or null
}

export interface MetricData {
  id: string;
  name: string;
  description: string;
  yDomain: [number, number];
  thresholds: ThresholdBand[];
  clinicalInterpretation: string;
  scores: SystemScore[];
}

export interface SmallMultiplesData {
  systems: SystemInfo[];
  metrics: MetricData[];
  improvementSlope: {
    fromSystemId: string;
    toSystemId: string;
    showByDefault: boolean;
  };
}

// Heatmap types
export interface ProblemCode {
  code: string;
  label: string;
  severity: 2 | 3 | 4 | 5;
  confidence: number;
}

export interface CaseMetadata {
  case_id: string;
  narrative_excerpt: string;
  gold_doc_count: number;
  keyword_idf_avg: number;
  negation_density: number;
  difficulty_score: number; // 0-1
  severity_band: 2 | 3 | 4 | 5;
  problem_category: string;
}

export interface DetectionQuality {
  f1_score: number;
  glyph: '✓' | '⚠' | '✗';
}

export interface SystemPerformance {
  system_name: string;
  ndcg: number;
  map: number;
  mrr: number;
  delta_vs_baseline: number;
  rank_among_systems: number;
  is_significant: boolean;
}

export interface RetrievedDocument {
  doc_id: string;
  relevance_label: 0 | 1 | 2;
  snippet: string;
}

export interface CaseRow {
  metadata: CaseMetadata;
  detected_codes: ProblemCode[];
  detection_quality: DetectionQuality;
  system_performances: Record<string, SystemPerformance>;
  top_retrieved_docs?: RetrievedDocument[];
  explanation?: string;
}

export interface ProblemCategoryAggregate {
  category_name: string;
  case_count: number;
  avg_delta_improvement: number;
  severity_distribution: Record<2 | 3 | 4 | 5, number>;
}

export interface HeatmapData {
  cases: CaseRow[];
  systems: string[];
  baseline_system: string;
  category_aggregates: ProblemCategoryAggregate[];
}

// Simulator types
export interface ParameterDefinition {
  key: string;
  type: 'float' | 'enum' | 'boolean';
  range?: [number, number];
  options?: string[];
  default: number | string | boolean;
  step?: number;
  unit?: string | null;
}

export interface ParameterGroup {
  id: string;
  label: string;
  color: string;
  parameters: ParameterDefinition[];
  impact_summary: string;
  affects_ranking: boolean; // NEW: indicates if this actually changes ranking
}

export interface ClinicalPreset {
  label: string;
  params: Record<string, number | string | boolean>;
  scenario: string;
}

export interface SimulatorMetrics {
  ndcg15: number;
  map15: number;
  mrr: number;
}

export interface ProblemContribution {
  problem: string;
  C_p_q: number; // detection confidence
  P_d_p: number; // document-problem match
  P_p: number;   // prior
  idf: number;   // specificity
  G_neg: number; // negation gate
}

export interface DocumentPreview {
  doc_id: string;
  title: string;
  rerank_score: number;
  boost: number;
  final_score: number;
  problem_breakdown: ProblemContribution[];
}

export interface NegationTrace {
  query_term: string;
  window_size: number;
  negated: boolean;
  scope_start: number;
  scope_end: number;
}

export interface SimulatorResponse {
  metrics: SimulatorMetrics;
  top_documents: DocumentPreview[];
  negation_trace: Map<string, NegationTrace>;
  alerts: string[];
}

export interface ParameterState {
  [key: string]: number | string | boolean;
}
