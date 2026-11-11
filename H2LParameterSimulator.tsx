import React, { useState, useMemo } from 'react';
import { Slider } from '@/components/ui/slider';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { AlertTriangle, Info, Zap } from 'lucide-react';

// ============================================================================
// TYPES
// ============================================================================

interface H2LParameters {
  // === ACTIVE PARAMETERS (affect ranking) ===
  matchingMode: 'fuzzy' | 'strict' | 'hybrid';
  marginM: number;           // MARGIN_M: contribution decay steepness
  marginTau: number;         // MARGIN_TAU: focus threshold
  alpha: number;             // ALPHA: base boost strength
  adaptiveAlphaEnable: boolean;
  negLambda: number;         // NEG_LAMBDA: negation dampening
  detectionThreshold: number;

  // === DISPLAY-ONLY (per-problem constants, don't change ranking) ===
  bayesianPrior: number;     // P(p): same for all docs
  idfWeight: number;         // IDF: same for all docs
  polarityGateMin: number;   // Gates: same for all docs
}

interface ClinicalPreset {
  name: string;
  description: string;
  params: H2LParameters;
  useCase: string;
}

interface SimulationMetrics {
  precision: number;
  recall: number;
  f1: number;
  avgConfidence: number;
  detectedProblems: number;
  falsePositives: number;
}

interface DocumentPreview {
  id: string;
  title: string;
  score: number;
  problems: { code: string; contribution: number; }[];
}

// ============================================================================
// CLINICAL PRESETS
// ============================================================================

const CLINICAL_PRESETS: ClinicalPreset[] = [
  {
    name: 'Balanced',
    description: 'General-purpose clinical decision support',
    useCase: 'Routine diagnosis, standard patient complexity',
    params: {
      matchingMode: 'hybrid',
      marginM: 1.5,
      marginTau: 0.4,
      alpha: 1.0,
      adaptiveAlphaEnable: true,
      negLambda: 0.5,
      detectionThreshold: 0.3,
      bayesianPrior: 0.5,
      idfWeight: 1.0,
      polarityGateMin: 0.1,
    },
  },
  {
    name: 'High-Risk',
    description: 'Maximize recall for critical conditions',
    useCase: 'Emergency, ICU, life-threatening presentations',
    params: {
      matchingMode: 'fuzzy',
      marginM: 1.0,
      marginTau: 0.3,
      alpha: 1.5,
      adaptiveAlphaEnable: true,
      negLambda: 0.3,
      detectionThreshold: 0.2,
      bayesianPrior: 0.5,
      idfWeight: 1.0,
      polarityGateMin: 0.1,
    },
  },
  {
    name: 'Precision',
    description: 'Minimize false positives',
    useCase: 'Differential narrowing, specialist review',
    params: {
      matchingMode: 'strict',
      marginM: 2.0,
      marginTau: 0.5,
      alpha: 0.8,
      adaptiveAlphaEnable: false,
      negLambda: 0.7,
      detectionThreshold: 0.5,
      bayesianPrior: 0.5,
      idfWeight: 1.0,
      polarityGateMin: 0.1,
    },
  },
  {
    name: 'Research',
    description: 'Maximum sensitivity for discovery',
    useCase: 'Rare disease investigation, retrospective analysis',
    params: {
      matchingMode: 'fuzzy',
      marginM: 1.2,
      marginTau: 0.35,
      alpha: 1.3,
      adaptiveAlphaEnable: true,
      negLambda: 0.4,
      detectionThreshold: 0.15,
      bayesianPrior: 0.5,
      idfWeight: 1.0,
      polarityGateMin: 0.1,
    },
  },
  {
    name: 'Conservative',
    description: 'High confidence, low noise',
    useCase: 'Primary care screening, resource-constrained settings',
    params: {
      matchingMode: 'strict',
      marginM: 2.2,
      marginTau: 0.55,
      alpha: 0.7,
      adaptiveAlphaEnable: false,
      negLambda: 0.8,
      detectionThreshold: 0.6,
      bayesianPrior: 0.5,
      idfWeight: 1.0,
      polarityGateMin: 0.1,
    },
  },
];

// SIMULATION LOGIC
// ============================================================================

/**
 * Simulate H2L retrieval with given parameters
 * In production, this would call the actual H2L retrieval API
 */
function simulateRetrieval(params: H2LParameters): {
  metrics: SimulationMetrics;
  documents: DocumentPreview[];
  timeSeriesData: any[];
} {
  // Mock simulation - replace with actual API call in production
  const basePerformance = {
    precision: 0.72,
    recall: 0.68,
    f1: 0.70,
  };

  // Calculate impact of active parameters
  let precisionDelta = 0;
  let recallDelta = 0;

  // Matching mode impact
  if (params.matchingMode === 'strict') {
    precisionDelta += 0.08;
    recallDelta -= 0.05;
  } else if (params.matchingMode === 'fuzzy') {
    precisionDelta -= 0.05;
    recallDelta += 0.08;
  }

  // Margin impact (higher M = stricter focus)
  precisionDelta += (params.marginM - 1.5) * 0.05;
  recallDelta -= (params.marginM - 1.5) * 0.03;

  // Alpha impact (higher boost = more aggressive)
  recallDelta += (params.alpha - 1.0) * 0.06;
  precisionDelta -= (params.alpha - 1.0) * 0.02;

  // Adaptive alpha helps both
  if (params.adaptiveAlphaEnable) {
    precisionDelta += 0.03;
    recallDelta += 0.02;
  }

  // Detection threshold impact
  precisionDelta += (params.detectionThreshold - 0.3) * 0.15;
  recallDelta -= (params.detectionThreshold - 0.3) * 0.20;

  // Negation dampening (higher = fewer false positives)
  precisionDelta += (params.negLambda - 0.5) * 0.04;

  const precision = Math.max(0.3, Math.min(0.95, basePerformance.precision + precisionDelta));
  const recall = Math.max(0.3, Math.min(0.95, basePerformance.recall + recallDelta));
  const f1 = (2 * precision * recall) / (precision + recall);

  const metrics: SimulationMetrics = {
    precision,
    recall,
    f1,
    avgConfidence: 0.45 + params.alpha * 0.15 - params.detectionThreshold * 0.1,
    detectedProblems: Math.round(12 * recall),
    falsePositives: Math.round(12 * (1 - precision) * recall),
  };

  // Mock document previews
  const documents: DocumentPreview[] = [
    {
      id: 'D001',
      title: 'Chest pain, dyspnea, orthopnea - 3 days',
      score: 0.87 * params.alpha,
      problems: [
        { code: 'HEART_FAILURE', contribution: 0.42 },
        { code: 'PULM_EDEMA', contribution: 0.28 },
        { code: 'MI', contribution: 0.17 },
      ],
    },
    {
      id: 'D002',
      title: 'Fever, cough, pleuritic pain - acute onset',
      score: 0.73 * params.alpha,
      problems: [
        { code: 'PNEUMONIA', contribution: 0.51 },
        { code: 'PLEURITIS', contribution: 0.22 },
      ],
    },
    {
      id: 'D003',
      title: 'Abdominal pain RUQ, jaundice, clay stools',
      score: 0.68 * params.alpha,
      problems: [
        { code: 'CHOLESTASIS', contribution: 0.38 },
        { code: 'HEPATITIS', contribution: 0.30 },
      ],
    },
  ].filter(d => d.score > params.detectionThreshold);

  // Time series data for chart
  const timeSeriesData = [
    { iteration: 0, precision: 0.65, recall: 0.60, f1: 0.62 },
    { iteration: 1, precision: 0.68, recall: 0.64, f1: 0.66 },
    { iteration: 2, precision: precision * 0.95, recall: recall * 0.92, f1: f1 * 0.93 },
    { iteration: 3, precision, recall, f1 },
  ];

  return { metrics, documents, timeSeriesData };
}

// ============================================================================
// MAIN COMPONENT
// ============================================================================

export function H2LParameterSimulator() {
  const [params, setParams] = useState<H2LParameters>(CLINICAL_PRESETS[0].params);
  const [activePreset, setActivePreset] = useState<string>('Balanced');

  // Simulate retrieval with current parameters
  const simulation = useMemo(() => simulateRetrieval(params), [params]);

  const updateParam = <K extends keyof H2LParameters>(
    key: K,
    value: H2LParameters[K]
  ) => {
    setParams(prev => ({ ...prev, [key]: value }));
    setActivePreset('Custom');
  };

  const loadPreset = (preset: ClinicalPreset) => {
    setParams(preset.params);
    setActivePreset(preset.name);
  };

  return (
    <div className="w-full max-w-7xl mx-auto p-6 space-y-6 bg-[#0B0E14] text-[#F8FAFC]">
      {/* Header */}
      <div className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight">
          H2L Parameter Simulator
        </h1>
        <p className="text-[#94A3B8]">
          Real-time simulation of Hierarchical-to-Linear retrieval behavior across parameter configurations
        </p>
      </div>

      {/* Critical Warning */}
      <Alert className="border-[#F59E0B] bg-[#F59E0B]/10">
        <AlertTriangle className="h-4 w-4 text-[#F59E0B]" />
        <AlertDescription className="text-[#F8FAFC]">
          <strong>Parameter Classification:</strong> Some parameters (Bayesian prior, IDF, Polarity gates)
          are <strong>per-problem constants</strong> — they shift all document scores equally and
          <strong>do not change relative ranking</strong>. Only parameters marked with <Zap className="inline h-3 w-3 text-[#38BDF8]" />
          affect retrieval results.
        </AlertDescription>
      </Alert>

      {/* Clinical Presets */}
      <Card className="bg-[#1E293B] border-[#334155]">
        <CardHeader>
          <CardTitle className="text-[#F8FAFC]">Clinical Presets</CardTitle>
          <CardDescription className="text-[#94A3B8]">
            Evidence-based configurations for common clinical scenarios
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-3">
            {CLINICAL_PRESETS.map((preset) => (
              <button
                key={preset.name}
                onClick={() => loadPreset(preset)}
                className={`p-4 rounded-lg border-2 transition-all text-left ${
                  activePreset === preset.name
                    ? 'border-[#38BDF8] bg-[#38BDF8]/10'
                    : 'border-[#334155] bg-[#0F172A] hover:border-[#475569]'
                }`}
              >
                <div className="font-medium text-[#F8FAFC] mb-1">{preset.name}</div>
                <div className="text-xs text-[#94A3B8] mb-2">{preset.description}</div>
                <Badge variant="outline" className="text-xs border-[#475569] text-[#CBD5E1]">
                  {preset.useCase.split(',')[0]}
                </Badge>
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Parameters */}
        <div className="lg:col-span-2 space-y-6">
          <Tabs defaultValue="active" className="w-full">
            <TabsList className="grid w-full grid-cols-2 bg-[#1E293B]">
              <TabsTrigger value="active" className="data-[state=active]:bg-[#38BDF8] data-[state=active]:text-[#0B0E14]">
                <Zap className="h-4 w-4 mr-2" />
                Active Parameters
              </TabsTrigger>
              <TabsTrigger value="display" className="data-[state=active]:bg-[#475569]">
                <Info className="h-4 w-4 mr-2" />
                Display Only
              </TabsTrigger>
            </TabsList>

            {/* ACTIVE PARAMETERS TAB */}
            <TabsContent value="active" className="space-y-4 mt-4">
              <Card className="bg-[#1E293B] border-[#334155]">
                <CardHeader>
                  <CardTitle className="text-[#F8FAFC] flex items-center gap-2">
                    <Zap className="h-4 w-4 text-[#38BDF8]" />
                    Semantic Matching
                  </CardTitle>
                  <CardDescription className="text-[#94A3B8]">
                    Controls how P(d|p) document-problem match is computed
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Matching Mode */}
                  <div className="space-y-2">
                    <label className="text-sm font-medium text-[#F8FAFC]">
                      Matching Mode
                    </label>
                    <div className="grid grid-cols-3 gap-2">
                      {(['fuzzy', 'hybrid', 'strict'] as const).map((mode) => (
                        <button
                          key={mode}
                          onClick={() => updateParam('matchingMode', mode)}
                          className={`py-2 px-3 rounded-md text-sm font-medium transition-all ${
                            params.matchingMode === mode
                              ? 'bg-[#38BDF8] text-[#0B0E14]'
                              : 'bg-[#0F172A] text-[#94A3B8] border border-[#334155] hover:border-[#475569]'
                          }`}
                        >
                          {mode.charAt(0).toUpperCase() + mode.slice(1)}
                        </button>
                      ))}
                    </div>
                    <p className="text-xs text-[#64748B]">
                      {params.matchingMode === 'fuzzy' && 'High recall, accepts partial matches'}
                      {params.matchingMode === 'hybrid' && 'Balanced precision and recall'}
                      {params.matchingMode === 'strict' && 'High precision, exact matches only'}
                    </p>
                  </div>

                  {/* Margin M */}
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <label className="text-sm font-medium text-[#F8FAFC]">
                        Margin M (Contribution Decay)
                      </label>
                      <span className="text-sm font-mono text-[#38BDF8]">
                        {params.marginM.toFixed(2)}
                      </span>
                    </div>
                    <Slider
                      value={[params.marginM]}
                      onValueChange={([v]) => updateParam('marginM', v)}
                      min={0.5}
                      max={3.0}
                      step={0.1}
                      className="w-full"
                    />
                    <p className="text-xs text-[#64748B]">
                      Higher values = steeper decay, focus on top-ranked problems
                    </p>
                  </div>

                  {/* Margin Tau */}
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <label className="text-sm font-medium text-[#F8FAFC]">
                        Margin τ (Focus Threshold)
                      </label>
                      <span className="text-sm font-mono text-[#38BDF8]">
                        {params.marginTau.toFixed(2)}
                      </span>
                    </div>
                    <Slider
                      value={[params.marginTau]}
                      onValueChange={([v]) => updateParam('marginTau', v)}
                      min={0.1}
                      max={0.8}
                      step={0.05}
                      className="w-full"
                    />
                    <p className="text-xs text-[#64748B]">
                      Minimum contribution to include in boost calculation
                    </p>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-[#1E293B] border-[#334155]">
                <CardHeader>
                  <CardTitle className="text-[#F8FAFC] flex items-center gap-2">
                    <Zap className="h-4 w-4 text-[#38BDF8]" />
                    Boost Strength (α_eff)
                  </CardTitle>
                  <CardDescription className="text-[#94A3B8]">
                    Controls how aggressively problem-matched documents are promoted
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Alpha */}
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <label className="text-sm font-medium text-[#F8FAFC]">
                        Base Alpha (α)
                      </label>
                      <span className="text-sm font-mono text-[#38BDF8]">
                        {params.alpha.toFixed(2)}
                      </span>
                    </div>
                    <Slider
                      value={[params.alpha]}
                      onValueChange={([v]) => updateParam('alpha', v)}
                      min={0.5}
                      max={2.0}
                      step={0.1}
                      className="w-full"
                    />
                    <p className="text-xs text-[#64748B]">
                      Boost magnitude: 1.0 = baseline, &gt;1.0 = aggressive, &lt;1.0 = conservative
                    </p>
                  </div>

                  {/* Adaptive Alpha */}
                  <div className="flex items-center justify-between p-3 rounded-md bg-[#0F172A] border border-[#334155]">
                    <div className="space-y-1">
                      <label className="text-sm font-medium text-[#F8FAFC]">
                        Adaptive Alpha
                      </label>
                      <p className="text-xs text-[#64748B]">
                        Modulate boost based on problem-document confidence
                      </p>
                    </div>
                    <button
                      onClick={() => updateParam('adaptiveAlphaEnable', !params.adaptiveAlphaEnable)}
                      className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                        params.adaptiveAlphaEnable ? 'bg-[#38BDF8]' : 'bg-[#475569]'
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          params.adaptiveAlphaEnable ? 'translate-x-6' : 'translate-x-1'
                        }`}
                      />
                    </button>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-[#1E293B] border-[#334155]">
                <CardHeader>
                  <CardTitle className="text-[#F8FAFC] flex items-center gap-2">
                    <Zap className="h-4 w-4 text-[#38BDF8]" />
                    Detection & Negation
                  </CardTitle>
                  <CardDescription className="text-[#94A3B8]">
                    Confidence threshold and negation handling
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Detection Threshold */}
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <label className="text-sm font-medium text-[#F8FAFC]">
                        Detection Threshold
                      </label>
                      <span className="text-sm font-mono text-[#38BDF8]">
                        {params.detectionThreshold.toFixed(2)}
                      </span>
                    </div>
                    <Slider
                      value={[params.detectionThreshold]}
                      onValueChange={([v]) => updateParam('detectionThreshold', v)}
                      min={0.1}
                      max={0.8}
                      step={0.05}
                      className="w-full"
                    />
                    <p className="text-xs text-[#64748B]">
                      Minimum confidence to report a problem detection
                    </p>
                  </div>

                  {/* Negation Lambda */}
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <label className="text-sm font-medium text-[#F8FAFC]">
                        Negation Dampening (λ)
                      </label>
                      <span className="text-sm font-mono text-[#38BDF8]">
                        {params.negLambda.toFixed(2)}
                      </span>
                    </div>
                    <Slider
                      value={[params.negLambda]}
                      onValueChange={([v]) => updateParam('negLambda', v)}
                      min={0.0}
                      max={1.0}
                      step={0.1}
                      className="w-full"
                    />
                    <p className="text-xs text-[#64748B]">
                      How strongly negated findings reduce problem scores
                    </p>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* DISPLAY-ONLY PARAMETERS TAB */}
            <TabsContent value="display" className="space-y-4 mt-4">
              <Alert className="border-[#64748B] bg-[#1E293B]">
                <Info className="h-4 w-4 text-[#94A3B8]" />
                <AlertDescription className="text-[#CBD5E1]">
                  These parameters are <strong>per-problem constants</strong>. Changing them shifts
                  all document scores by the same amount, so <strong>relative ranking remains unchanged</strong>.
                  They are shown for completeness but do not affect retrieval behavior.
                </AlertDescription>
              </Alert>

              <Card className="bg-[#1E293B] border-[#334155] opacity-60">
                <CardHeader>
                  <CardTitle className="text-[#94A3B8] flex items-center gap-2">
                    <Info className="h-4 w-4" />
                    Bayesian Prior P(p)
                  </CardTitle>
                  <CardDescription className="text-[#64748B]">
                    Base problem prevalence (applied equally to all documents)
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2">
                  <div className="flex justify-between">
                    <label className="text-sm font-medium text-[#94A3B8]">Prior Weight</label>
                    <span className="text-sm font-mono text-[#64748B]">
                      {params.bayesianPrior.toFixed(2)}
                    </span>
                  </div>
                  <Slider
                    value={[params.bayesianPrior]}
                    onValueChange={([v]) => updateParam('bayesianPrior', v)}
                    min={0.1}
                    max={0.9}
                    step={0.1}
                    className="w-full"
                    disabled
                  />
                  <p className="text-xs text-[#475569]">
                    ⚠ Does not affect ranking (shifts all scores equally)
                  </p>
                </CardContent>
              </Card>

              <Card className="bg-[#1E293B] border-[#334155] opacity-60">
                <CardHeader>
                  <CardTitle className="text-[#94A3B8] flex items-center gap-2">
                    <Info className="h-4 w-4" />
                    IDF Specificity
                  </CardTitle>
                  <CardDescription className="text-[#64748B]">
                    Term frequency weighting (applied to all documents)
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2">
                  <div className="flex justify-between">
                    <label className="text-sm font-medium text-[#94A3B8]">IDF Weight</label>
                    <span className="text-sm font-mono text-[#64748B]">
                      {params.idfWeight.toFixed(2)}
                    </span>
                  </div>
                  <Slider
                    value={[params.idfWeight]}
                    onValueChange={([v]) => updateParam('idfWeight', v)}
                    min={0.0}
                    max={2.0}
                    step={0.1}
                    className="w-full"
                    disabled
                  />
                  <p className="text-xs text-[#475569]">
                    ⚠ Does not affect ranking (per-problem constant)
                  </p>
                </CardContent>
              </Card>

              <Card className="bg-[#1E293B] border-[#334155] opacity-60">
                <CardHeader>
                  <CardTitle className="text-[#94A3B8] flex items-center gap-2">
                    <Info className="h-4 w-4" />
                    Polarity Gates
                  </CardTitle>
                  <CardDescription className="text-[#64748B]">
                    Minimum polarity threshold (applied equally)
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2">
                  <div className="flex justify-between">
                    <label className="text-sm font-medium text-[#94A3B8]">Gate Minimum</label>
                    <span className="text-sm font-mono text-[#64748B]">
                      {params.polarityGateMin.toFixed(2)}
                    </span>
                  </div>
                  <Slider
                    value={[params.polarityGateMin]}
                    onValueChange={([v]) => updateParam('polarityGateMin', v)}
                    min={0.0}
                    max={0.5}
                    step={0.05}
                    className="w-full"
                    disabled
                  />
                  <p className="text-xs text-[#475569]">
                    ⚠ Does not affect ranking (per-problem constant)
                  </p>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>

        {/* Right Column: Real-time Feedback */}
        <div className="space-y-6">
          {/* Performance Metrics */}
          <Card className="bg-[#1E293B] border-[#334155]">
            <CardHeader>
              <CardTitle className="text-[#F8FAFC]">Performance Metrics</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3">
                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-[#94A3B8]">Precision</span>
                    <span className="font-mono text-[#38BDF8]">
                      {(simulation.metrics.precision * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-2 bg-[#0F172A] rounded-full overflow-hidden">
                    <div
                      className="h-full bg-[#38BDF8] transition-all duration-300"
                      style={{ width: `${simulation.metrics.precision * 100}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-[#94A3B8]">Recall</span>
                    <span className="font-mono text-[#22D3EE]">
                      {(simulation.metrics.recall * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-2 bg-[#0F172A] rounded-full overflow-hidden">
                    <div
                      className="h-full bg-[#22D3EE] transition-all duration-300"
                      style={{ width: `${simulation.metrics.recall * 100}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-[#94A3B8]">F1 Score</span>
                    <span className="font-mono text-[#4FD1C5]">
                      {(simulation.metrics.f1 * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-2 bg-[#0F172A] rounded-full overflow-hidden">
                    <div
                      className="h-full bg-[#4FD1C5] transition-all duration-300"
                      style={{ width: `${simulation.metrics.f1 * 100}%` }}
                    />
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 pt-2 border-t border-[#334155]">
                <div className="p-3 rounded-md bg-[#0F172A]">
                  <div className="text-xs text-[#94A3B8] mb-1">Detected</div>
                  <div className="text-xl font-semibold text-[#F8FAFC]">
                    {simulation.metrics.detectedProblems}
                  </div>
                </div>
                <div className="p-3 rounded-md bg-[#0F172A]">
                  <div className="text-xs text-[#94A3B8] mb-1">False +</div>
                  <div className="text-xl font-semibold text-[#F97316]">
                    {simulation.metrics.falsePositives}
                  </div>
                </div>
              </div>

              <div className="p-3 rounded-md bg-[#0F172A] border border-[#334155]">
                <div className="text-xs text-[#94A3B8] mb-1">Avg Confidence</div>
                <div className="text-lg font-semibold text-[#F8FAFC]">
                  {(simulation.metrics.avgConfidence * 100).toFixed(1)}%
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Active Preset Info */}
          <Card className="bg-[#1E293B] border-[#334155]">
            <CardHeader>
              <CardTitle className="text-[#F8FAFC]">Active Configuration</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <Badge className="bg-[#38BDF8] text-[#0B0E14]">
                    {activePreset}
                  </Badge>
                  {activePreset === 'Custom' && (
                    <span className="text-xs text-[#64748B]">Modified</span>
                  )}
                </div>
                {activePreset !== 'Custom' && (
                  <p className="text-sm text-[#94A3B8]">
                    {CLINICAL_PRESETS.find(p => p.name === activePreset)?.description}
                  </p>
                )}
                <div className="pt-2 border-t border-[#334155]">
                  <Button
                    onClick={() => loadPreset(CLINICAL_PRESETS[0])}
                    variant="outline"
                    className="w-full border-[#334155] text-[#CBD5E1] hover:bg-[#334155]"
                  >
                    Reset to Balanced
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Performance Chart */}
      <Card className="bg-[#1E293B] border-[#334155]">
        <CardHeader>
          <CardTitle className="text-[#F8FAFC]">Performance Evolution</CardTitle>
          <CardDescription className="text-[#94A3B8]">
            Simulated retrieval quality over iterations
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={simulation.timeSeriesData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis
                dataKey="iteration"
                stroke="#94A3B8"
                tick={{ fill: '#94A3B8', fontSize: 12 }}
                label={{ value: 'Iteration', position: 'insideBottom', offset: -5, fill: '#94A3B8' }}
              />
              <YAxis
                stroke="#94A3B8"
                tick={{ fill: '#94A3B8', fontSize: 12 }}
                domain={[0, 1]}
                label={{ value: 'Score', angle: -90, position: 'insideLeft', fill: '#94A3B8' }}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0F172A',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  color: '#F8FAFC',
                }}
              />
              <Legend
                wrapperStyle={{ color: '#94A3B8' }}
                iconType="line"
              />
              <Line
                type="monotone"
                dataKey="precision"
                stroke="#38BDF8"
                strokeWidth={2}
                dot={{ fill: '#38BDF8', r: 4 }}
                name="Precision"
              />
              <Line
                type="monotone"
                dataKey="recall"
                stroke="#22D3EE"
                strokeWidth={2}
                dot={{ fill: '#22D3EE', r: 4 }}
                name="Recall"
              />
              <Line
                type="monotone"
                dataKey="f1"
                stroke="#4FD1C5"
                strokeWidth={2}
                dot={{ fill: '#4FD1C5', r: 4 }}
                name="F1 Score"
              />
            </LineChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Document Preview */}
      <Card className="bg-[#1E293B] border-[#334155]">
        <CardHeader>
          <CardTitle className="text-[#F8FAFC]">Top Retrieved Documents</CardTitle>
          <CardDescription className="text-[#94A3B8]">
            Document ranking with problem contribution breakdown
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {simulation.documents.length === 0 ? (
            <div className="p-8 text-center text-[#64748B]">
              <AlertTriangle className="h-8 w-8 mx-auto mb-2 opacity-50" />
              <p className="text-sm">
                No documents meet detection threshold ({params.detectionThreshold.toFixed(2)})
              </p>
            </div>
          ) : (
            simulation.documents.map((doc, idx) => (
              <div
                key={doc.id}
                className="p-4 rounded-lg bg-[#0F172A] border border-[#334155] hover:border-[#475569] transition-colors"
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-mono text-[#64748B]">
                        #{idx + 1}
                      </span>
                      <span className="text-sm font-medium text-[#F8FAFC]">
                        {doc.title}
                      </span>
                    </div>
                    <div className="text-xs text-[#64748B]">{doc.id}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-semibold text-[#38BDF8]">
                      {doc.score.toFixed(3)}
                    </div>
                    <div className="text-xs text-[#64748B]">score</div>
                  </div>
                </div>

                {/* Problem Contributions */}
                <div className="space-y-2">
                  <div className="text-xs font-medium text-[#94A3B8] mb-2">
                    Problem Contributions
                  </div>
                  {doc.problems.map((problem) => (
                    <div key={problem.code} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="text-[#CBD5E1] font-mono">
                          {problem.code}
                        </span>
                        <span className="text-[#64748B]">
                          {(problem.contribution * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="h-1.5 bg-[#1E293B] rounded-full overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-[#38BDF8] to-[#22D3EE] transition-all duration-300"
                          style={{ width: `${problem.contribution * 100}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      {/* Problem Contribution Distribution */}
      <Card className="bg-[#1E293B] border-[#334155]">
        <CardHeader>
          <CardTitle className="text-[#F8FAFC]">Problem Distribution</CardTitle>
          <CardDescription className="text-[#94A3B8]">
            Aggregate problem contribution across retrieved documents
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart
              data={[
                { problem: 'HEART_FAILURE', contribution: 0.42, docs: 3 },
                { problem: 'PNEUMONIA', contribution: 0.51, docs: 2 },
                { problem: 'CHOLESTASIS', contribution: 0.38, docs: 2 },
                { problem: 'PULM_EDEMA', contribution: 0.28, docs: 1 },
                { problem: 'MI', contribution: 0.17, docs: 1 },
              ].filter((_, i) => i < simulation.documents.length * 2)}
              layout="vertical"
              margin={{ left: 100 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis
                type="number"
                stroke="#94A3B8"
                tick={{ fill: '#94A3B8', fontSize: 12 }}
                domain={[0, 1]}
              />
              <YAxis
                type="category"
                dataKey="problem"
                stroke="#94A3B8"
                tick={{ fill: '#94A3B8', fontSize: 11 }}
                width={90}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0F172A',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  color: '#F8FAFC',
                }}
                formatter={(value: any, name: string) => {
                  if (name === 'contribution') return [(value * 100).toFixed(1) + '%', 'Contribution'];
                  return [value, 'Documents'];
                }}
              />
              <Bar dataKey="contribution" fill="#38BDF8" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Technical Notes */}
      <Card className="bg-[#1E293B] border-[#334155]">
        <CardHeader>
          <CardTitle className="text-[#F8FAFC]">Implementation Notes</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm text-[#94A3B8]">
          <div className="space-y-2">
            <h4 className="font-medium text-[#F8FAFC]">Active Parameters (Affect Ranking)</h4>
            <ul className="space-y-1 text-xs list-disc list-inside text-[#CBD5E1]">
              <li><code className="text-[#38BDF8]">MATCHING_MODE</code> — semantic matching strategy</li>
              <li><code className="text-[#38BDF8]">MARGIN_M, MARGIN_TAU</code> — contribution decay and focus</li>
              <li><code className="text-[#38BDF8]">ALPHA, ADAPTIVE_ALPHA_ENABLE</code> — boost strength</li>
              <li><code className="text-[#38BDF8]">NEG_LAMBDA</code> — negation dampening</li>
              <li><code className="text-[#38BDF8]">DETECTION_THRESHOLD</code> — minimum confidence cutoff</li>
            </ul>
          </div>

          <div className="space-y-2">
            <h4 className="font-medium text-[#F8FAFC]">Display-Only Parameters (Do Not Affect Ranking)</h4>
            <ul className="space-y-1 text-xs list-disc list-inside text-[#64748B]">
              <li><code>P(p)</code> — Bayesian prior (per-problem constant)</li>
              <li><code>IDF</code> — term frequency (per-problem constant)</li>
              <li><code>POLARITY_GATES</code> — polarity threshold (per-problem constant)</li>
            </ul>
          </div>

          <div className="space-y-2">
            <h4 className="font-medium text-[#F8FAFC]">Non-Functional Parameters (Removed)</h4>
            <ul className="space-y-1 text-xs list-disc list-inside text-[#64748B]">
              <li><code>IDF_CORPUS_SIZE</code> — declared but never read</li>
              <li><code>EPSILON</code> — unused in code</li>
              <li><code>L1_WEIGHT_BETA</code> — legacy parameter</li>
            </ul>
          </div>

          <Alert className="border-[#F97316] bg-[#F97316]/10 mt-4">
            <AlertTriangle className="h-4 w-4 text-[#F97316]" />
            <AlertDescription className="text-[#F8FAFC] text-xs">
              <strong>Production Deployment:</strong> Replace <code>simulateRetrieval()</code> with
              actual H2L API calls. Current implementation uses mock data for demonstration.
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>
    </div>
  );
}

// ============================================================================
// EXPORT
// ============================================================================

export default H2LParameterSimulator;