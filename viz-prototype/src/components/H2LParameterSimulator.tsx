import React, { useState, useEffect, useMemo } from 'react';
import * as Slider from '@radix-ui/react-slider';
import * as Tooltip from '@radix-ui/react-tooltip';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, ResponsiveContainer, Legend } from 'recharts';
import { cn, debounce } from '@/utils/helpers';

// ============================================================================
// TYPE DEFINITIONS
// ============================================================================

interface ParameterState {
  // Detection & Confidence
  detection_threshold: number;
  calibration_t_base: number;
  calibration_t_range: number;

  // Semantic Matching (affects P(d|p))
  matching_mode: 'soft' | 'keyword_soft' | 'hard';
  temperature: number;
  margin_m: number;
  margin_tau: number;
  gate_weight: number;
  gate_bias: number;

  // Boost Strength (affects α_eff)
  alpha: number;
  adaptive_alpha_enable: boolean;
  adaptive_alpha_gamma: number;
  adaptive_alpha_delta: number;

  // Negation
  neg_lambda: number;
  adaptive_window_mode: 'balanced' | 'safety' | 'fixed';

  // Constants (read-only, for reference)
  prior_mode: 'severity' | 'uniform';
  dirichlet_mu: number;
  idf_enable: boolean;
  co_occurrence_gamma: number;
}

interface MetricHistory {
  timestamp: number;
  ndcg15: number;
  map15: number;
  mrr: number;
  label: string;
}

interface DocumentPreview {
  doc_id: string;
  title: string;
  rank: number;
  rerank_score: number;
  boost_multiplier: number;
  final_score: number;
  problem_contributions: {
    problem_code: string;
    problem_name: string;
    C_p_q: number;      // Detection confidence
    P_d_p: number;      // Document-problem match (AFFECTED BY SLIDERS)
    P_p: number;        // Prior (CONSTANT per problem)
    idf: number;        // Specificity (CONSTANT per problem)
    G_neg: number;      // Negation gate (CONSTANT per problem)
    total_contribution: number;
  }[];
}

interface ClinicalPreset {
  id: string;
  name: string;
  icon: string;
  description: string;
  scenario: string;
  params: Partial<ParameterState>;
  expected_behavior: string;
}

// ============================================================================
// CLINICAL PRESETS
// ============================================================================

const PRESETS: ClinicalPreset[] = [
  {
    id: 'balanced',
    name: 'Balanced',
    icon: '⚖️',
    description: 'ใช้งานทั่วไป สมดุล precision-recall',
    scenario: 'General-purpose retrieval across all problem types',
    params: {
      detection_threshold: 0.25,
      alpha: 1.5,
      neg_lambda: 0.60,
      matching_mode: 'soft',
      margin_m: 0.30,
      adaptive_window_mode: 'balanced',
    },
    expected_behavior: 'Moderate detection sensitivity, standard boost strength, balanced negation detection'
  },
  {
    id: 'high_risk',
    name: 'High-Risk Priority',
    icon: '⚡',
    description: 'ไม่พลาดปัญหารุนแรง (ยอมรับ false positive)',
    scenario: 'Emergency services, child protection, high-stakes cases',
    params: {
      detection_threshold: 0.15,  // ต่ำกว่า → จับได้มากขึ้น
      alpha: 2.0,                  // boost แรงขึ้น
      neg_lambda: 0.40,            // อ่อนต่อปฏิเสธ
      matching_mode: 'soft',
      margin_m: 0.20,              // lower threshold
      adaptive_window_mode: 'safety',
    },
    expected_behavior: '↑ Recall (catch more serious problems), ↓ Precision (more false positives), higher computational cost'
  },
  {
    id: 'precision',
    name: 'Precision Mode',
    icon: '🔍',
    description: 'ความแม่นยำสูง ไม่เอา false positive',
    scenario: 'Quality-critical documentation, audit trails, legal compliance',
    params: {
      detection_threshold: 0.50,  // สูงกว่า → เลือกเฉพาะมั่นใจ
      alpha: 1.0,                  // boost อ่อนลง
      neg_lambda: 0.80,            // กรองเข้มงวด
      matching_mode: 'soft',
      margin_m: 0.40,              // stricter relevance
      adaptive_window_mode: 'balanced',
    },
    expected_behavior: '↓ Recall (may miss edge cases), ↑ Precision (fewer false positives), lower noise'
  },
  {
    id: 'research',
    name: 'Research/Audit',
    icon: '🔬',
    description: 'ครอบคลุมสูงสุด เก็บทุกอย่าง',
    scenario: 'Research studies, comprehensive audits, pattern discovery',
    params: {
      detection_threshold: 0.10,  // เก็บเกือบทุกอย่าง
      alpha: 2.5,                  // boost แรงสุด
      neg_lambda: 0.30,            // อ่อนมาก
      matching_mode: 'soft',
      margin_m: 0.15,              // very permissive
      adaptive_window_mode: 'safety',
    },
    expected_behavior: 'Maximum coverage, high recall, many candidates, suitable for exploratory analysis'
  },
  {
    id: 'conservative',
    name: 'Conservative',
    icon: '🛡️',
    description: 'ระมัดระวังสูง หลีกเลี่ยง false positive',
    scenario: 'High-liability cases, sensitive interventions, resource-constrained environments',
    params: {
      detection_threshold: 0.40,
      alpha: 0.8,
      neg_lambda: 0.85,
      matching_mode: 'soft',
      margin_m: 0.45,
      adaptive_window_mode: 'safety',
    },
    expected_behavior: 'Very low false positive rate, high confidence required, may miss borderline cases'
  },
];

// ============================================================================
// MAIN COMPONENT
// ============================================================================

export const H2LParameterSimulator: React.FC = () => {
  // State
  const [params, setParams] = useState<ParameterState>({
    detection_threshold: 0.25,
    calibration_t_base: 0.5,
    calibration_t_range: 1.5,
    matching_mode: 'soft',
    temperature: 0.1,
    margin_m: 0.30,
    margin_tau: 0.15,
    gate_weight: 5.0,
    gate_bias: -1.5,
    alpha: 1.5,
    adaptive_alpha_enable: true,
    adaptive_alpha_gamma: 0.3,
    adaptive_alpha_delta: 0.5,
    neg_lambda: 0.60,
    adaptive_window_mode: 'balanced',
    prior_mode: 'severity',
    dirichlet_mu: 2.0,
    idf_enable: true,
    co_occurrence_gamma: 0.3,
  });

  const [metricHistory, setMetricHistory] = useState<MetricHistory[]>([
    { timestamp: 0, ndcg15: 0.456, map15: 0.312, mrr: 0.589, label: 'Baseline' }
  ]);

  const [documents, setDocuments] = useState<DocumentPreview[]>([]);
  const [selectedPreset, setSelectedPreset] = useState<string>('balanced');
  const [isSimulating, setIsSimulating] = useState(false);
  const [comparisonMode, setComparisonMode] = useState(false);

  // Debounced simulation
  const simulatePerformance = useMemo(
    () => debounce(async (newParams: ParameterState) => {
      setIsSimulating(true);

      // Mock API call (replace with real endpoint)
      await new Promise(resolve => setTimeout(resolve, 300));

      // Simulate metrics based on params
      const baseNDCG = 0.456;
      const baseMAP = 0.312;
      const baseMRR = 0.589;

      // Alpha affects boost strength
      const alphaEffect = (newParams.alpha - 1.5) * 0.05;

      // Detection threshold affects recall
      const thresholdEffect = (0.25 - newParams.detection_threshold) * 0.1;

      // Margin affects precision
      const marginEffect = (newParams.margin_m - 0.30) * 0.08;

      const newNDCG = Math.max(0.2, Math.min(0.8, baseNDCG + alphaEffect + thresholdEffect));
      const newMAP = Math.max(0.15, Math.min(0.6, baseMAP + alphaEffect + marginEffect));
      const newMRR = Math.max(0.3, Math.min(0.9, baseMRR + alphaEffect));

      // Add to history
      setMetricHistory(prev => [
        ...prev.slice(-9), // Keep last 10
        {
          timestamp: Date.now(),
          ndcg15: newNDCG,
          map15: newMAP,
          mrr: newMRR,
          label: ''
        }
      ]);

      // Mock document previews
      setDocuments([
        {
          doc_id: 'doc_089',
          title: 'แนวทางการจัดการปัญหาการใช้สุราในครอบครัว',
          rank: 1,
          rerank_score: 0.75,
          boost_multiplier: 1.0 + (newParams.alpha / 2),
          final_score: 0.75 * (1.0 + newParams.alpha / 2),
          problem_contributions: [
            {
              problem_code: '1601',
              problem_name: 'การใช้สุราและแอลกอฮอล์',
              C_p_q: 0.85,
              P_d_p: 0.72 * (1.0 - Math.abs(newParams.margin_m - 0.30)), // CHANGES with margin
              P_p: 0.30,   // CONSTANT (prior)
              idf: 1.85,   // CONSTANT (specificity)
              G_neg: 1.0 - newParams.neg_lambda * 0.2, // CONSTANT (polarity)
              total_contribution: 0.45
            },
            {
              problem_code: 'F32',
              problem_name: 'ซึมเศร้า',
              C_p_q: 0.68,
              P_d_p: 0.45 * (1.0 - Math.abs(newParams.margin_m - 0.30)),
              P_p: 0.25,
              idf: 1.62,
              G_neg: 1.0,
              total_contribution: 0.28
            },
          ]
        },
        {
          doc_id: 'doc_125',
          title: 'การประเมินความเสี่ยงการฆ่าตัวตายในเด็กและเยาวชน',
          rank: 2,
          rerank_score: 0.68,
          boost_multiplier: 1.0 + (newParams.alpha / 3),
          final_score: 0.68 * (1.0 + newParams.alpha / 3),
          problem_contributions: [
            {
              problem_code: 'X60-X84',
              problem_name: 'การทำร้ายตัวเอง',
              C_p_q: 0.78,
              P_d_p: 0.82 * (1.0 - Math.abs(newParams.margin_m - 0.30)),
              P_p: 0.40,
              idf: 2.15,
              G_neg: 1.0,
              total_contribution: 0.62
            },
          ]
        },
      ]);

      setIsSimulating(false);
    }, 300),
    []
  );

  // Effect: simulate when params change
  useEffect(() => {
    simulatePerformance(params);
  }, [params, simulatePerformance]);

  // Handlers
  const handleParamChange = (key: keyof ParameterState, value: any) => {
    setParams(prev => ({ ...prev, [key]: value }));
  };

  const loadPreset = (presetId: string) => {
    const preset = PRESETS.find(p => p.id === presetId);
    if (!preset) return;

    setSelectedPreset(presetId);
    setParams(prev => ({ ...prev, ...preset.params }));

    // Add marker to history
    setMetricHistory(prev => [
      ...prev,
      {
        timestamp: Date.now(),
        ndcg15: 0,
        map15: 0,
        mrr: 0,
        label: preset.name
      }
    ]);
  };

  const resetToBaseline = () => {
    const baseline = PRESETS.find(p => p.id === 'balanced');
    if (baseline) {
      setParams(prev => ({ ...prev, ...baseline.params }));
      setSelectedPreset('balanced');
    }
  };

  // Current metrics
  const currentMetrics = metricHistory[metricHistory.length - 1];
  const baselineMetrics = metricHistory[0];
  const deltaNDCG = currentMetrics.ndcg15 - baselineMetrics.ndcg15;
  const deltaMAP = currentMetrics.map15 - baselineMetrics.map15;
  const deltaMRR = currentMetrics.mrr - baselineMetrics.mrr;

  return (
    <Tooltip.Provider delayDuration={200}>
      <div className="w-full bg-navy-900 rounded-xl border border-slate-700">
        {/* Header */}
        <div className="p-6 border-b border-slate-700">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h2 className="text-xl font-bold text-slate-50 mb-1">
                H2L Parameter Simulator
              </h2>
              <p className="text-sm text-slate-400">
                Explore how parameters affect retrieval performance in real-time
              </p>
            </div>

            {/* Preset Selector */}
            <div className="flex items-center gap-2">
              <label className="text-xs text-slate-400 uppercase tracking-wide">
                Clinical Preset
              </label>
              <select
                value={selectedPreset}
                onChange={(e) => loadPreset(e.target.value)}
                className="px-3 py-2 bg-slate-800 text-slate-200 rounded-lg border border-slate-600 text-sm focus-ring"
              >
                {PRESETS.map(preset => (
                  <option key={preset.id} value={preset.id}>
                    {preset.icon} {preset.name}
                  </option>
                ))}
              </select>
              <button
                onClick={resetToBaseline}
                className="px-3 py-2 bg-slate-800 text-slate-300 rounded-lg border border-slate-600 text-sm hover:bg-slate-700 transition-all focus-ring"
              >
                Reset
              </button>
            </div>
          </div>

          {/* Preset Description */}
          {selectedPreset && (
            <div className="bg-slate-800/50 rounded-lg p-3 border border-slate-700/50">
              <div className="text-xs text-slate-400 mb-1">Current Scenario</div>
              <div className="text-sm text-slate-200">
                {PRESETS.find(p => p.id === selectedPreset)?.description}
              </div>
            </div>
          )}
        </div>

        {/* Main Content Grid */}
        <div className="grid grid-cols-12 gap-6 p-6">

          {/* Left Panel: Parameters */}
          <div className="col-span-4 space-y-6">
            <ParameterSection
              title="🎯 Parameters That Affect Ranking"
              description="These directly change document order"
            >
              <ParameterSlider
                label="Detection Threshold"
                value={params.detection_threshold}
                onChange={(v) => handleParamChange('detection_threshold', v)}
                min={0.05}
                max={0.95}
                step={0.05}
                format={(v) => v.toFixed(2)}
                tooltip="Minimum confidence to report a problem. Lower = more candidates, higher recall."
                impact="🔴 HIGH IMPACT"
                affectsRanking={true}
                clinicalMeaning="ค่าต่ำ → จับได้มากขึ้น แต่อาจมี false positive | ค่าสูง → จับเฉพาะมั่นใจ แต่อาจพลาด"
              />

              <ParameterSlider
                label="Boost Strength (α)"
                value={params.alpha}
                onChange={(v) => handleParamChange('alpha', v)}
                min={0.5}
                max={3.0}
                step={0.1}
                format={(v) => v.toFixed(1)}
                tooltip="Controls how much detected problems boost document scores"
                impact="🔴 HIGH IMPACT"
                affectsRanking={true}
                clinicalMeaning="ค่าสูง → ปัญหาที่ตรวจพบมีอิทธิพลมาก | ค่าต่ำ → ให้น้ำหนัก reranker มากกว่า"
              />

              <ParameterSlider
                label="Semantic Margin (m)"
                value={params.margin_m}
                onChange={(v) => handleParamChange('margin_m', v)}
                min={0.0}
                max={1.0}
                step={0.05}
                format={(v) => v.toFixed(2)}
                tooltip="Relevance boundary for document-problem matching. Affects P(d|p)."
                impact="🟠 MEDIUM IMPACT"
                affectsRanking={true}
                clinicalMeaning="ค่าสูง → ต้องคล้ายมาก เข้มงวด | ค่าต่ำ → ยอมรับคล้ายพอสมควร"
              />

              <ParameterSlider
                label="Negation Strength (λ)"
                value={params.neg_lambda}
                onChange={(v) => handleParamChange('neg_lambda', v)}
                min={0.0}
                max={1.0}
                step={0.05}
                format={(v) => v.toFixed(2)}
                tooltip="How strongly to dampen negated problems (e.g., 'does NOT drink')"
                impact="🟡 LOW-MEDIUM IMPACT"
                affectsRanking={true}
                clinicalMeaning="ค่าสูง → กรองปฏิเสธเข้มงวด ลด false positive | ค่าต่ำ → อ่อนปรน อาจพลาด negation"
              />
            </ParameterSection>

            <ParameterSection
              title="📚 Constants (Reference Only)"
              description="Per-problem values - don't change ranking order"
              isConstant={true}
            >
              <ConstantDisplay
                label="Bayesian Prior P(p)"
                value={`Severity-based (${params.prior_mode})`}
                explanation="Computed from problem severity and frequency. Same for all documents with this problem."
              />

              <ConstantDisplay
                label="IDF Specificity"
                value={params.idf_enable ? "Enabled (corpus-based)" : "Disabled"}
                explanation="Inverse document frequency. Rare problems get higher weights. Same across documents."
              />

              <ConstantDisplay
                label="Polarity Gates G_neg"
                value={`f(NEG_LAMBDA=${params.neg_lambda.toFixed(2)})`}
                explanation="Computed from negation detection. Applied uniformly per problem across all documents."
              />

              <ConstantDisplay
                label="Co-occurrence Bonus"
                value={`γ = ${params.co_occurrence_gamma.toFixed(2)}`}
                explanation="Boosts problems that often appear together (e.g., depression + abuse). Problem-level constant."
              />
            </ParameterSection>
          </div>

          {/* Center Panel: Real-time Metrics */}
          <div className="col-span-5 space-y-6">
            {/* Current Metrics Dashboard */}
            <div className="card">
              <h3 className="text-sm font-semibold text-slate-300 mb-4">
                Real-Time Performance
                {isSimulating && (
                  <span className="ml-2 text-xs text-cyan-400 animate-pulse">● Simulating...</span>
                )}
              </h3>

              <div className="grid grid-cols-3 gap-4 mb-4">
                <MetricCard
                  label="nDCG@15"
                  value={currentMetrics.ndcg15}
                  delta={deltaNDCG}
                  format={(v) => v.toFixed(3)}
                />
                <MetricCard
                  label="MAP@15"
                  value={currentMetrics.map15}
                  delta={deltaMAP}
                  format={(v) => v.toFixed(3)}
                />
                <MetricCard
                  label="MRR"
                  value={currentMetrics.mrr}
                  delta={deltaMRR}
                  format={(v) => v.toFixed(3)}
                />
              </div>

              {/* Metrics Chart */}
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={metricHistory}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                  <XAxis
                    dataKey="timestamp"
                    tick={{ fill: '#94A3B8', fontSize: 10 }}
                    tickFormatter={() => ''}
                  />
                  <YAxis
                    domain={[0, 1]}
                    tick={{ fill: '#94A3B8', fontSize: 10 }}
                  />
                  <Legend
                    wrapperStyle={{ fontSize: '11px' }}
                    iconType="line"
                  />
                  <Line
                    type="monotone"
                    dataKey="ndcg15"
                    stroke="#22D3EE"
                    strokeWidth={2}
                    dot={false}
                    name="nDCG@15"
                  />
                  <Line
                    type="monotone"
                    dataKey="map15"
                    stroke="#F59E0B"
                    strokeWidth={2}
                    dot={false}
                    name="MAP@15"
                  />
                  <Line
                    type="monotone"
                    dataKey="mrr"
                    stroke="#10B981"
                    strokeWidth={2}
                    dot={false}
                    name="MRR"
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>

            {/* Problem Contribution Breakdown */}
            <div className="card">
              <h3 className="text-sm font-semibold text-slate-300 mb-4">
                Problem Contribution Analysis
              </h3>

              {documents[0] && (
                <div className="space-y-3">
                  {documents[0].problem_contributions.map((contrib, idx) => (
                    <div key={idx} className="bg-slate-800/50 rounded-lg p-3">
                      <div className="flex justify-between items-start mb-2">
                        <div>
                          <div className="text-xs font-mono text-cyan-400">{contrib.problem_code}</div>
                          <div className="text-sm text-slate-200">{contrib.problem_name}</div>
                        </div>
                        <div className="text-right">
                          <div className="text-lg font-bold text-slate-50 tabular-nums">
                            +{contrib.total_contribution.toFixed(3)}
                          </div>
                          <div className="text-2xs text-slate-400">boost</div>
                        </div>
                      </div>

                      <div className="space-y-1">
                        <ContributionBar
                          label="Detection C(p|q)"
                          value={contrib.C_p_q}
                          color="cyan"
                          isConstant={false}
                        />
                        <ContributionBar
                          label="Match P(d|p)"
                          value={contrib.P_d_p}
                          color="sky"
                          isConstant={false}
                          highlight={true}
                        />
                        <ContributionBar
                          label="Prior P(p)"
                          value={contrib.P_p}
                          color="slate"
                          isConstant={true}
                        />
                        <ContributionBar
                          label="IDF"
                          value={contrib.idf / 3}
                          color="slate"
                          isConstant={true}
                        />
                        <ContributionBar
                          label="G_neg"
                          value={contrib.G_neg}
                          color="slate"
                          isConstant={true}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Right Panel: Document Preview */}
          <div className="col-span-3 space-y-6">
            <div className="card">
              <h3 className="text-sm font-semibold text-slate-300 mb-4">
                Top Retrieved Documents
              </h3>

              <div className="space-y-3">
                {documents.map((doc, idx) => (
                  <div
                    key={idx}
                    className="bg-slate-800/50 rounded-lg p-3 hover:bg-slate-800 transition-all cursor-pointer"
                  >
                    <div className="flex items-start gap-2 mb-2">
                      <div className="flex-shrink-0 w-6 h-6 rounded-full bg-cyan-500/20 flex items-center justify-center">
                        <span className="text-xs font-bold text-cyan-400">
                          {doc.rank}
                        </span>
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="text-xs text-slate-200 font-medium leading-tight mb-1">
                          {doc.title}
                        </div>
                        <div className="text-2xs text-slate-500 font-mono">
                          {doc.doc_id}
                        </div>
                      </div>
                    </div>

                    <div className="space-y-1">
                      <ScoreRow
                        label="Rerank"
                        value={doc.rerank_score}
                        color="slate"
                      />
                      <ScoreRow
                        label="× Boost"
                        value={doc.boost_multiplier}
                        color="cyan"
                      />
                      <ScoreRow
                        label="= Final"
                        value={doc.final_score}
                        color="sky"
                        bold
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Clinical Interpretation */}
            <div className="card bg-slate-800/30">
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
                💡 Clinical Interpretation
              </h3>
              <div className="text-sm text-slate-300 leading-relaxed space-y-2">
                {selectedPreset && (
                  <>
                    <p className="text-xs text-cyan-400 font-medium">
                      {PRESETS.find(p => p.id === selectedPreset)?.expected_behavior}
                    </p>
                    <p className="text-2xs text-slate-400">
                      {PRESETS.find(p => p.id === selectedPreset)?.scenario}
                    </p>
                  </>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </Tooltip.Provider>
  );
};

// ============================================================================
// SUBCOMPONENTS
// ============================================================================

interface ParameterSectionProps {
  title: string;
  description: string;
  isConstant?: boolean;
  children: React.ReactNode;
}

const ParameterSection: React.FC<ParameterSectionProps> = ({
  title,
  description,
  isConstant = false,
  children
}) => (
  <div className={cn(
    "card",
    isConstant && "bg-slate-800/30 border-slate-700/50"
  )}>
    <div className="mb-4">
      <h3 className="text-sm font-semibold text-slate-200 mb-1">{title}</h3>
      <p className="text-xs text-slate-400">{description}</p>
    </div>
    <div className="space-y-4">
      {children}
    </div>
  </div>
);

interface ParameterSliderProps {
  label: string;
  value: number;
  onChange: (value: number) => void;
  min: number;
  max: number;
  step: number;
  format: (value: number) => string;
  tooltip: string;
  impact: string;
  affectsRanking: boolean;
  clinicalMeaning: string;
}

const ParameterSlider: React.FC<ParameterSliderProps> = ({
  label,
  value,
  onChange,
  min,
  max,
  step,
  format,
  tooltip,
  impact,
  affectsRanking,
  clinicalMeaning
}) => (
  <div className="space-y-2">
    <div className="flex justify-between items-center">
      <Tooltip.Root>
        <Tooltip.Trigger asChild>
          <div className="flex items-center gap-2 cursor-help">
            <span className="text-sm text-slate-200">{label}</span>
            <span className="text-2xs px-1.5 py-0.5 rounded bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">
              {impact}
            </span>
          </div>
        </Tooltip.Trigger>
        <Tooltip.Portal>
          <Tooltip.Content className="tooltip max-w-xs z-50">
            <p className="mb-2">{tooltip}</p>
            <p className="text-2xs text-slate-400 italic">{clinicalMeaning}</p>
            <Tooltip.Arrow className="fill-slate-800" />
          </Tooltip.Content>
        </Tooltip.Portal>
      </Tooltip.Root>

      <span className="text-sm font-mono font-semibold text-cyan-400 tabular-nums">
        {format(value)}
      </span>
    </div>

    <Slider.Root
      className="relative flex items-center select-none touch-none w-full h-5"
      value={[value]}
      onValueChange={([v]) => onChange(v)}
      min={min}
      max={max}
      step={step}
    >
      <Slider.Track className="bg-slate-700 relative grow rounded-full h-2">
        <Slider.Range className="absolute bg-cyan-500 rounded-full h-full" />
      </Slider.Track>
      <Slider.Thumb
        className="block w-5 h-5 bg-slate-50 rounded-full hover:bg-cyan-100 focus:outline-none focus:ring-2 focus:ring-cyan-400 focus:ring-offset-2 focus:ring-offset-navy-900 cursor-grab active:cursor-grabbing shadow-md"
        aria-label={label}
      />
    </Slider.Root>
  </div>
);

interface ConstantDisplayProps {
  label: string;
  value: string;
  explanation: string;
}

const ConstantDisplay: React.FC<ConstantDisplayProps> = ({ label, value, explanation }) => (
  <Tooltip.Root>
    <Tooltip.Trigger asChild>
      <div className="flex justify-between items-start p-2 rounded bg-slate-800/30 cursor-help">
        <span className="text-sm text-slate-400">{label}</span>
        <span className="text-sm font-mono text-slate-500">{value}</span>
      </div>
    </Tooltip.Trigger>
    <Tooltip.Portal>
      <Tooltip.Content className="tooltip max-w-xs z-50">
        {explanation}
        <Tooltip.Arrow className="fill-slate-800" />
      </Tooltip.Content>
    </Tooltip.Portal>
  </Tooltip.Root>
);

interface MetricCardProps {
  label: string;
  value: number;
  delta: number;
  format: (v: number) => string;
}

const MetricCard: React.FC<MetricCardProps> = ({ label, value, delta, format }) => (
  <div className="bg-slate-800/50 rounded-lg p-3">
    <div className="text-xs text-slate-400 mb-1">{label}</div>
    <div className="text-2xl font-bold text-slate-50 tabular-nums mb-1">
      {format(value)}
    </div>
    <div className={cn(
      "text-xs font-medium tabular-nums",
      delta > 0 ? "text-sky-400" : delta < 0 ? "text-red-400" : "text-slate-500"
    )}>
      {delta > 0 && "+"}{format(delta)} ({((delta / value) * 100).toFixed(1)}%)
    </div>
  </div>
);

interface ContributionBarProps {
  label: string;
  value: number;
  color: string;
  isConstant: boolean;
  highlight?: boolean;
}

const ContributionBar: React.FC<ContributionBarProps> = ({
  label,
  value,
  color,
  isConstant,
  highlight = false
}) => (
  <div className="flex items-center gap-2">
    <span className={cn(
      "text-2xs w-20",
      isConstant ? "text-slate-500" : "text-slate-300"
    )}>
      {label}
      {isConstant && " 🔒"}
    </span>
    <div className="flex-1 h-4 bg-slate-700/50 rounded-full overflow-hidden">
      <div
        className={cn(
          "h-full rounded-full transition-all duration-300",
          color === "cyan" && "bg-cyan-500",
          color === "sky" && "bg-sky-500",
          color === "slate" && "bg-slate-600",
          highlight && "animate-pulse-cyan"
        )}
        style={{ width: `${Math.min(value * 100, 100)}%` }}
      />
    </div>
    <span className="text-2xs text-slate-400 w-10 text-right tabular-nums">
      {value.toFixed(2)}
    </span>
  </div>
);

interface ScoreRowProps {
  label: string;
  value: number;
  color: string;
  bold?: boolean;
}

const ScoreRow: React.FC<ScoreRowProps> = ({ label, value, color, bold = false }) => (
  <div className="flex justify-between items-center text-xs">
    <span className="text-slate-400">{label}</span>
    <span className={cn(
      "font-mono tabular-nums",
      color === "slate" && "text-slate-300",
      color === "cyan" && "text-cyan-400",
      color === "sky" && "text-sky-400",
      bold && "font-bold"
    )}>
      {value.toFixed(3)}
    </span>
  </div>
);

export default H2LParameterSimulator;
