import React from 'react';
import { ClinicalRetrievalHeatmap } from './ClinicalRetrievalHeatmap';

// ============================================================================
// EXAMPLE DATA GENERATOR
// ============================================================================

const generateExampleData = () => {
  const systems = ['Dense', 'H2L', 'H2L+Hybrid', 'H2L+Rerank', 'BM25', 'Baseline'];

  const categories = [
    'Cardiovascular',
    'Respiratory',
    'Neurological',
    'Gastrointestinal',
    'Endocrine',
    'Renal'
  ];

  const severities: Array<'critical' | 'high' | 'moderate' | 'low'> = ['critical', 'high', 'moderate', 'low'];

  const exampleCodes = [
    { code: 'I21.0', description: 'Acute transmural MI of anterior wall', severity: 'high' as const },
    { code: 'I50.9', description: 'Heart failure, unspecified', severity: 'high' as const },
    { code: 'E11.9', description: 'Type 2 diabetes mellitus without complications', severity: 'medium' as const },
    { code: 'I10', description: 'Essential hypertension', severity: 'medium' as const },
    { code: 'J44.1', description: 'COPD with acute exacerbation', severity: 'high' as const },
    { code: 'N18.3', description: 'Chronic kidney disease, stage 3', severity: 'medium' as const },
    { code: 'G40.909', description: 'Epilepsy, unspecified', severity: 'medium' as const },
    { code: 'K29.70', description: 'Gastritis, unspecified', severity: 'low' as const },
  ];

  const chiefs = [
    'Chest pain radiating to left arm',
    'Shortness of breath at rest',
    'Altered mental status',
    'Severe abdominal pain',
    'Syncope with palpitations',
    'Acute onset confusion',
    'Persistent vomiting',
    'Severe headache with vision changes'
  ];

  const demographics = [
    '65F, HTN, DM2',
    '72M, CAD, CKD3',
    '58F, COPD, HTN',
    '81M, AF, CHF',
    '69F, DM2, HLD',
    '54M, HTN, Obesity'
  ];

  const cases = Array.from({ length: 30 }, (_, i) => {
    const caseId = `CASE_${String(i + 1).padStart(3, '0')}`;
    const category = categories[i % categories.length];
    const difficulty = Math.random() * 0.6 + 0.2; // 0.2 - 0.8
    const severity = severities[Math.floor(Math.random() * severities.length)];

    // Generate detection quality based on difficulty
    const baseF1 = 0.9 - difficulty * 0.4;
    const f1 = baseF1 + (Math.random() - 0.5) * 0.1;
    const precision = f1 + (Math.random() - 0.5) * 0.05;
    const recall = f1 - (Math.random() - 0.5) * 0.05;

    let glyph: '✓' | '◐' | '✗';
    if (f1 >= 0.85) glyph = '✓';
    else if (f1 >= 0.65) glyph = '◐';
    else glyph = '✗';

    // Generate detected codes (2-4 codes per case)
    const numCodes = Math.floor(Math.random() * 3) + 2;
    const detected_codes = Array.from({ length: numCodes }, (_, j) => {
      const code = exampleCodes[Math.floor(Math.random() * exampleCodes.length)];
      return {
        ...code,
        confidence: 0.7 + Math.random() * 0.3
      };
    });

    // Generate system performances
    const baselineNDCG = 0.5 + Math.random() * 0.2;
    const performances = systems.map((sysId, sysIdx) => {
      let ndcg: number;

      // Simulate realistic performance differences
      if (sysId === 'Baseline') {
        ndcg = baselineNDCG;
      } else if (sysId === 'H2L+Hybrid') {
        ndcg = baselineNDCG + 0.15 + Math.random() * 0.15; // Best performer
      } else if (sysId === 'H2L+Rerank') {
        ndcg = baselineNDCG + 0.10 + Math.random() * 0.12;
      } else if (sysId === 'H2L') {
        ndcg = baselineNDCG + 0.08 + Math.random() * 0.10;
      } else if (sysId === 'Dense') {
        ndcg = baselineNDCG + 0.05 + Math.random() * 0.08;
      } else {
        ndcg = baselineNDCG + Math.random() * 0.05;
      }

      ndcg = Math.min(0.95, Math.max(0.3, ndcg)); // Clamp

      const delta = ndcg - baselineNDCG;
      const is_significant = Math.abs(delta) > 0.05 && Math.random() > 0.3;

      return {
        system_id: sysId,
        system_name: sysId,
        ndcg,
        delta_vs_baseline: delta,
        is_significant,
        rank: sysIdx + 1 // Will be re-sorted
      };
    });

    // Sort by nDCG and assign ranks
    performances.sort((a, b) => b.ndcg - a.ndcg);
    performances.forEach((p, idx) => p.rank = idx + 1);

    return {
      case_id: caseId,
      patient_demographics: demographics[i % demographics.length],
      chief_complaint: chiefs[i % chiefs.length],
      severity,
      difficulty,
      problem_category: category,
      detected_codes,
      detection_quality: {
        f1_score: f1,
        precision,
        recall,
        glyph
      },
      performances
    };
  });

  return { cases, systems };
};

// ============================================================================
// EXAMPLE USAGE COMPONENT
// ============================================================================

export const HeatmapExample: React.FC = () => {
  const { cases, systems } = generateExampleData();

  return (
    <div className="min-h-screen bg-slate-950 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-50 mb-2">
            Clinical Retrieval System Evaluation
          </h1>
          <p className="text-slate-400">
            Interactive heatmap showing nDCG performance across {cases.length} clinical cases
            and {systems.length} retrieval systems
          </p>
        </div>

        {/* Legend */}
        <div className="mb-6 p-6 bg-slate-900 rounded-lg border border-slate-800">
          <h2 className="text-sm font-semibold text-slate-300 mb-4 uppercase tracking-wide">
            Legend
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Color scale */}
            <div>
              <div className="text-xs text-slate-400 mb-2">Performance (nDCG)</div>
              <div className="flex items-center gap-2">
                <div className="h-6 w-full rounded"
                  style={{ background: 'linear-gradient(to right, #EF4444, #475569, #22D3EE)' }}
                />
              </div>
              <div className="flex justify-between text-xs text-slate-500 mt-1">
                <span>0.0 (Poor)</span>
                <span>0.5</span>
                <span>1.0 (Perfect)</span>
              </div>
            </div>

            {/* Glyphs */}
            <div>
              <div className="text-xs text-slate-400 mb-2">Detection Quality</div>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-green-400 text-lg">✓</span>
                  <span className="text-xs text-slate-300">Perfect (F1 ≥ 0.85)</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-orange-400 text-lg">◐</span>
                  <span className="text-xs text-slate-300">Partial (F1 0.65–0.85)</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-red-400 text-lg">✗</span>
                  <span className="text-xs text-slate-300">Poor (F1 &lt; 0.65)</span>
                </div>
              </div>
            </div>

            {/* Markers */}
            <div>
              <div className="text-xs text-slate-400 mb-2">Statistical Significance</div>
              <div className="flex items-center gap-2">
                <span className="text-orange-400 text-lg">✱</span>
                <span className="text-xs text-slate-300">p &lt; 0.05 vs. baseline</span>
              </div>
              <div className="mt-3 text-xs text-slate-400">
                Difficulty bar: <span className="text-green-400">green</span> (easy) →
                <span className="text-orange-400"> orange</span> (hard)
              </div>
            </div>
          </div>
        </div>

        {/* Heatmap */}
        <ClinicalRetrievalHeatmap
          cases={cases}
          systems={systems}
          height={600}
          className="shadow-2xl"
        />

        {/* Instructions */}
        <div className="mt-6 p-4 bg-slate-900 rounded border border-slate-800">
          <h3 className="text-sm font-semibold text-slate-300 mb-2">Interactions</h3>
          <ul className="text-xs text-slate-400 space-y-1">
            <li>• Hover over cells to see detailed performance metrics</li>
            <li>• Click any cell to open the drill-down panel with full case details</li>
            <li>• Use controls to sort by difficulty or category, or filter by problem type</li>
            <li>• Left margin shows: difficulty bar, category chip, detection glyph, and case summary</li>
          </ul>
        </div>
      </div>
    </div>
  );
};

export default HeatmapExample;
