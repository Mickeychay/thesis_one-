import React, { useState } from 'react';
import RetrievalMetricsSmallMultiples from './components/RetrievalMetricsSmallMultiples';
import ClinicalRetrievalHeatmap from './components/ClinicalRetrievalHeatmap';
import H2LParameterSimulator from './components/H2LParameterSimulator';

// Sample data for demonstration
const sampleSmallMultiplesData = {
  systems: [
    { id: 'bm25', name: 'BM25', color: '#64748B', order: 0 },
    { id: 'dense', name: 'Dense', color: '#6366F1', order: 1 },
    { id: 'hyde', name: 'HyDE', color: '#8B5CF6', order: 2 },
    { id: 'hybrid', name: 'Hybrid', color: '#F59E0B', order: 3 },
    { id: 'h2l', name: 'H2L', color: '#22D3EE', order: 4 },
  ],
  metrics: [
    {
      id: 'ndcg_15',
      name: 'nDCG@15',
      description: 'Ranking quality with position discount',
      yDomain: [0, 1] as [number, number],
      thresholds: [
        { value: 0.45, label: 'Good', color: '#10B981' },
        { value: 0.35, label: 'Acceptable', color: '#F59E0B' },
      ],
      clinicalInterpretation: 'How well the system prioritizes relevant documents',
      scores: [
        { systemId: 'bm25', mean: 0.38, ci95Lower: 0.35, ci95Upper: 0.41, significance: null },
        { systemId: 'dense', mean: 0.40, ci95Lower: 0.37, ci95Upper: 0.43, significance: '**' },
        { systemId: 'hyde', mean: 0.39, ci95Lower: 0.36, ci95Upper: 0.42, significance: '*' },
        { systemId: 'hybrid', mean: 0.42, ci95Lower: 0.39, ci95Upper: 0.45, significance: null },
        { systemId: 'h2l', mean: 0.50, ci95Lower: 0.47, ci95Upper: 0.53, significance: null },
      ],
    },
    {
      id: 'map_15',
      name: 'MAP@15',
      description: 'Average precision across all relevant documents',
      yDomain: [0, 0.5] as [number, number],
      thresholds: [
        { value: 0.30, label: 'High precision', color: '#10B981' },
        { value: 0.20, label: 'Usable', color: '#F59E0B' },
      ],
      clinicalInterpretation: 'Fraction of top results that are useful',
      scores: [
        { systemId: 'bm25', mean: 0.25, ci95Lower: 0.22, ci95Upper: 0.28, significance: null },
        { systemId: 'dense', mean: 0.27, ci95Lower: 0.24, ci95Upper: 0.30, significance: '**' },
        { systemId: 'hyde', mean: 0.26, ci95Lower: 0.23, ci95Upper: 0.29, significance: '*' },
        { systemId: 'hybrid', mean: 0.29, ci95Lower: 0.26, ci95Upper: 0.32, significance: null },
        { systemId: 'h2l', mean: 0.35, ci95Lower: 0.32, ci95Upper: 0.38, significance: null },
      ],
    },
    {
      id: 'mrr',
      name: 'MRR',
      description: 'Reciprocal rank of first relevant document',
      yDomain: [0, 1] as [number, number],
      thresholds: [
        { value: 0.60, label: 'Fast', color: '#10B981' },
        { value: 0.40, label: 'Moderate', color: '#F59E0B' },
      ],
      clinicalInterpretation: 'How quickly worker finds first useful document',
      scores: [
        { systemId: 'bm25', mean: 0.50, ci95Lower: 0.46, ci95Upper: 0.54, significance: null },
        { systemId: 'dense', mean: 0.52, ci95Lower: 0.48, ci95Upper: 0.56, significance: '**' },
        { systemId: 'hyde', mean: 0.51, ci95Lower: 0.47, ci95Upper: 0.55, significance: '*' },
        { systemId: 'hybrid', mean: 0.56, ci95Lower: 0.52, ci95Upper: 0.60, significance: null },
        { systemId: 'h2l', mean: 0.65, ci95Lower: 0.61, ci95Upper: 0.69, significance: null },
      ],
    },
  ],
  improvementSlope: {
    fromSystemId: 'hybrid',
    toSystemId: 'h2l',
    showByDefault: true,
  },
};

const sampleHeatmapData = {
  cases: [
    {
      metadata: {
        case_id: 'CASE_001',
        narrative_excerpt: 'ผู้รับบริการอายุ 35 ปี มีปัญหาการใช้สุราและมีปัญหาในครอบครัว...',
        gold_doc_count: 8,
        keyword_idf_avg: 3.5,
        negation_density: 0.15,
        difficulty_score: 0.42,
        severity_band: 4 as 2 | 3 | 4 | 5,
        problem_category: 'Substance',
      },
      detected_codes: [
        { code: '1601', label: 'การใช้สุราและแอลกอฮอล์', severity: 4 as 2 | 3 | 4 | 5, confidence: 0.85 },
        { code: '0102', label: 'ปัญหาความขัดแย้งในครอบครัว', severity: 3 as 2 | 3 | 4 | 5, confidence: 0.72 },
      ],
      detection_quality: {
        f1_score: 0.88,
        glyph: '✓' as '✓' | '⚠' | '✗',
      },
      system_performances: {
        BM25: { system_name: 'BM25', ndcg: 0.45, map: 0.32, mrr: 0.55, delta_vs_baseline: 0.0, rank_among_systems: 5, is_significant: false },
        Dense: { system_name: 'Dense', ndcg: 0.52, map: 0.38, mrr: 0.62, delta_vs_baseline: 0.07, rank_among_systems: 3, is_significant: true },
        HyDE: { system_name: 'HyDE', ndcg: 0.49, map: 0.35, mrr: 0.58, delta_vs_baseline: 0.04, rank_among_systems: 4, is_significant: false },
        Hybrid: { system_name: 'Hybrid', ndcg: 0.58, map: 0.42, mrr: 0.68, delta_vs_baseline: 0.13, rank_among_systems: 2, is_significant: true },
        H2L: { system_name: 'H2L', ndcg: 0.72, map: 0.55, mrr: 0.78, delta_vs_baseline: 0.27, rank_among_systems: 1, is_significant: true },
      },
    },
    {
      metadata: {
        case_id: 'CASE_002',
        narrative_excerpt: 'เด็กหญิงอายุ 14 ปี มีอาการซึมเศร้าและมีแนวโน้มทำร้ายตัวเอง...',
        gold_doc_count: 6,
        keyword_idf_avg: 4.2,
        negation_density: 0.08,
        difficulty_score: 0.55,
        severity_band: 5 as 2 | 3 | 4 | 5,
        problem_category: 'Mental',
      },
      detected_codes: [
        { code: 'F32', label: 'ซึมเศร้า', severity: 4 as 2 | 3 | 4 | 5, confidence: 0.92 },
        { code: 'X60-X84', label: 'การทำร้ายตัวเอง', severity: 5 as 2 | 3 | 4 | 5, confidence: 0.78 },
      ],
      detection_quality: {
        f1_score: 0.91,
        glyph: '✓' as '✓' | '⚠' | '✗',
      },
      system_performances: {
        BM25: { system_name: 'BM25', ndcg: 0.38, map: 0.28, mrr: 0.48, delta_vs_baseline: 0.0, rank_among_systems: 5, is_significant: false },
        Dense: { system_name: 'Dense', ndcg: 0.48, map: 0.35, mrr: 0.58, delta_vs_baseline: 0.10, rank_among_systems: 4, is_significant: true },
        HyDE: { system_name: 'HyDE', ndcg: 0.52, map: 0.38, mrr: 0.62, delta_vs_baseline: 0.14, rank_among_systems: 3, is_significant: true },
        Hybrid: { system_name: 'Hybrid', ndcg: 0.62, map: 0.45, mrr: 0.72, delta_vs_baseline: 0.24, rank_among_systems: 2, is_significant: true },
        H2L: { system_name: 'H2L', ndcg: 0.78, map: 0.62, mrr: 0.85, delta_vs_baseline: 0.40, rank_among_systems: 1, is_significant: true },
      },
    },
  ],
  systems: ['BM25', 'Dense', 'HyDE', 'Hybrid', 'H2L'],
  baseline_system: 'BM25',
  category_aggregates: [
    {
      category_name: 'Substance',
      case_count: 1,
      avg_delta_improvement: 0.27,
      severity_distribution: { 2: 0, 3: 0, 4: 1, 5: 0 },
    },
    {
      category_name: 'Mental',
      case_count: 1,
      avg_delta_improvement: 0.40,
      severity_distribution: { 2: 0, 3: 0, 4: 0, 5: 1 },
    },
  ],
};

function App() {
  const [activeView, setActiveView] = useState<'small-multiples' | 'heatmap' | 'simulator'>('small-multiples');

  const handleDrillDown = (metricId: string, systemId: string) => {
    console.log(`Drill down: ${metricId} / ${systemId}`);
    // In real app: navigate to detailed view or open modal
  };

  return (
    <div className="min-h-screen bg-navy-950 p-8">
      {/* Header */}
      <header className="mb-8">
        <h1 className="text-3xl font-bold text-slate-50 mb-2">
          H2L System Evaluation
        </h1>
        <p className="text-slate-400 text-sm">
          Interactive visualizations for retrieval system performance analysis
        </p>
      </header>

      {/* View switcher */}
      <div className="flex gap-2 mb-6">
        <button
          onClick={() => setActiveView('small-multiples')}
          className={`px-4 py-2 rounded-lg font-medium transition-all focus-ring ${
            activeView === 'small-multiples'
              ? 'bg-cyan-500 text-slate-50'
              : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
          }`}
        >
          📊 Small Multiples
        </button>
        <button
          onClick={() => setActiveView('heatmap')}
          className={`px-4 py-2 rounded-lg font-medium transition-all focus-ring ${
            activeView === 'heatmap'
              ? 'bg-cyan-500 text-slate-50'
              : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
          }`}
        >
          🗺️ Enhanced Heatmap
        </button>
        <button
          onClick={() => setActiveView('simulator')}
          className={`px-4 py-2 rounded-lg font-medium transition-all focus-ring ${
            activeView === 'simulator'
              ? 'bg-cyan-500 text-slate-50'
              : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
          }`}
        >
          ⚙️ Parameter Simulator
        </button>
      </div>

      {/* Content */}
      <main>
        {activeView === 'small-multiples' && (
          <RetrievalMetricsSmallMultiples
            data={sampleSmallMultiplesData}
            onDrillDown={handleDrillDown}
          />
        )}

        {activeView === 'heatmap' && (
          <ClinicalRetrievalHeatmap
            data={sampleHeatmapData}
            height={600}
          />
        )}

        {activeView === 'simulator' && (
          <H2LParameterSimulator />
        )}
      </main>

      {/* Footer */}
      <footer className="mt-12 pt-6 border-t border-slate-800 text-slate-500 text-sm text-center">
        <p>
          H2L Thesis Visualizations · Built with React, Recharts, D3.js, and Tailwind CSS
        </p>
        <p className="mt-1 text-xs">
          Data shown is for demonstration. Load real data via data preparation scripts.
        </p>
      </footer>
    </div>
  );
}

export default App;
