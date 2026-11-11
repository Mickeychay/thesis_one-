import React, { useEffect, useRef, useState, useMemo } from 'react';
import * as d3 from 'd3';

// ============================================================================
// TYPE DEFINITIONS
// ============================================================================

interface DetectedCode {
  code: string;
  description: string;
  severity: 'high' | 'medium' | 'low';
  confidence: number; // 0-1
}

interface SystemPerformance {
  system_id: string;
  system_name: string;
  ndcg: number; // 0-1
  delta_vs_baseline: number; // can be negative
  is_significant: boolean;
  rank: number; // 1-indexed position in results
}

interface DetectionQuality {
  f1_score: number; // 0-1
  precision: number;
  recall: number;
  glyph: '✓' | '◐' | '✗'; // perfect / partial / poor
}

interface ClinicalCase {
  case_id: string;
  patient_demographics: string; // e.g., "65F, HTN, DM2"
  chief_complaint: string;
  severity: 'critical' | 'high' | 'moderate' | 'low';
  difficulty: number; // 0-1, computed complexity score
  problem_category: string; // e.g., "Cardiovascular", "Respiratory"
  detected_codes: DetectedCode[];
  detection_quality: DetectionQuality;
  performances: SystemPerformance[];
}

interface HeatmapProps {
  cases: ClinicalCase[];
  systems: string[]; // ordered list of system IDs
  width?: number;
  height?: number;
  className?: string;
}

// ============================================================================
// CONSTANTS
// ============================================================================

const CELL_WIDTH = 72;
const CELL_HEIGHT = 48;
const LABEL_WIDTH = 280;
const HEADER_HEIGHT = 120;
const DIFFICULTY_BAR_WIDTH = 12;
const MARGIN = { top: HEADER_HEIGHT, right: 24, bottom: 24, left: LABEL_WIDTH };

// Diverging color scale: red (poor) → slate (neutral) → cyan (excellent)
const PERFORMANCE_SCALE = d3.scaleLinear<string>()
  .domain([0, 0.5, 1])
  .range(['#EF4444', '#475569', '#22D3EE'])
  .clamp(true);

// Difficulty color scale: easy → hard
const DIFFICULTY_SCALE = d3.scaleLinear<string>()
  .domain([0, 1])
  .range(['#10B981', '#F59E0B'])
  .clamp(true);

// Problem category colors (10 distinct hues)
const CATEGORY_COLORS: Record<string, string> = {
  'Cardiovascular': '#EF4444',
  'Respiratory': '#3B82F6',
  'Neurological': '#8B5CF6',
  'Gastrointestinal': '#F59E0B',
  'Endocrine': '#10B981',
  'Renal': '#06B6D4',
  'Hematologic': '#EC4899',
  'Infectious': '#84CC16',
  'Musculoskeletal': '#6366F1',
  'Other': '#64748B',
};

// ============================================================================
// MAIN COMPONENT
// ============================================================================

export const ClinicalRetrievalHeatmap: React.FC<HeatmapProps> = ({
  cases,
  systems,
  width = 1200,
  height = 800,
  className = '',
}) => {
  const svgRef = useRef<SVGSVGElement>(null);
  const tooltipRef = useRef<HTMLDivElement>(null);
  const [selectedCase, setSelectedCase] = useState<ClinicalCase | null>(null);
  const [sortBy, setSortBy] = useState<'id' | 'difficulty' | 'category'>('id');
  const [filterCategory, setFilterCategory] = useState<string | null>(null);

  // Sort and filter cases
  const processedCases = useMemo(() => {
    let filtered = filterCategory
      ? cases.filter(c => c.problem_category === filterCategory)
      : cases;

    return filtered.sort((a, b) => {
      if (sortBy === 'difficulty') return b.difficulty - a.difficulty;
      if (sortBy === 'category') return a.problem_category.localeCompare(b.problem_category);
      return a.case_id.localeCompare(b.case_id);
    });
  }, [cases, sortBy, filterCategory]);

  const categories = useMemo(() =>
    Array.from(new Set(cases.map(c => c.problem_category))).sort(),
    [cases]
  );

  // Compute chart dimensions
  const chartWidth = systems.length * CELL_WIDTH;
  const chartHeight = processedCases.length * CELL_HEIGHT;
  const totalWidth = MARGIN.left + chartWidth + MARGIN.right;
  const totalHeight = MARGIN.top + chartHeight + MARGIN.bottom;

  useEffect(() => {
    if (!svgRef.current || processedCases.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll('*').remove();

    // ========================================================================
    // RENDER HEATMAP CELLS
    // ========================================================================

    const g = svg.append('g')
      .attr('transform', `translate(${MARGIN.left},${MARGIN.top})`);

    // Background grid
    g.append('g')
      .selectAll('rect')
      .data(processedCases.flatMap((caseData, i) =>
        systems.map((sys, j) => ({ caseData, i, sys, j }))
      ))
      .enter()
      .append('rect')
      .attr('x', d => d.j * CELL_WIDTH)
      .attr('y', d => d.i * CELL_HEIGHT)
      .attr('width', CELL_WIDTH)
      .attr('height', CELL_HEIGHT)
      .attr('fill', d => {
        const perf = d.caseData.performances.find(p => p.system_id === d.sys);
        return perf ? PERFORMANCE_SCALE(perf.ndcg) : '#1E293B';
      })
      .attr('stroke', '#334155')
      .attr('stroke-width', 0.5)
      .attr('rx', 2)
      .style('cursor', 'pointer')
      .on('mouseenter', function(event, d) {
        d3.select(this).attr('stroke-width', 2).attr('stroke', '#F8FAFC');
        showTooltip(event, d.caseData, d.sys);
      })
      .on('mouseleave', function() {
        d3.select(this).attr('stroke-width', 0.5).attr('stroke', '#334155');
        hideTooltip();
      })
      .on('click', (_, d) => setSelectedCase(d.caseData));

    // nDCG values as text
    g.append('g')
      .selectAll('text')
      .data(processedCases.flatMap((caseData, i) =>
        systems.map((sys, j) => ({ caseData, i, sys, j }))
      ))
      .enter()
      .append('text')
      .attr('x', d => d.j * CELL_WIDTH + CELL_WIDTH / 2)
      .attr('y', d => d.i * CELL_HEIGHT + CELL_HEIGHT / 2 - 4)
      .attr('text-anchor', 'middle')
      .attr('font-size', '14px')
      .attr('font-weight', '600')
      .attr('fill', '#F8FAFC')
      .attr('pointer-events', 'none')
      .text(d => {
        const perf = d.caseData.performances.find(p => p.system_id === d.sys);
        return perf ? perf.ndcg.toFixed(3) : '—';
      });

    // Significance markers (asterisks for p<0.05)
    g.append('g')
      .selectAll('text')
      .data(processedCases.flatMap((caseData, i) =>
        systems.map((sys, j) => ({ caseData, i, sys, j }))
      ))
      .enter()
      .filter(d => {
        const perf = d.caseData.performances.find(p => p.system_id === d.sys);
        return perf?.is_significant;
      })
      .append('text')
      .attr('x', d => d.j * CELL_WIDTH + CELL_WIDTH / 2)
      .attr('y', d => d.i * CELL_HEIGHT + CELL_HEIGHT / 2 + 10)
      .attr('text-anchor', 'middle')
      .attr('font-size', '12px')
      .attr('fill', '#F59E0B')
      .attr('pointer-events', 'none')
      .text('✱');

    // ========================================================================
    // RENDER ROW LABELS (LEFT SIDE)
    // ========================================================================

    const labels = svg.append('g')
      .attr('transform', `translate(0,${MARGIN.top})`);

    // Difficulty bars
    labels.append('g')
      .selectAll('rect')
      .data(processedCases)
      .enter()
      .append('rect')
      .attr('x', 8)
      .attr('y', (_, i) => i * CELL_HEIGHT + 6)
      .attr('width', DIFFICULTY_BAR_WIDTH)
      .attr('height', d => d.difficulty * (CELL_HEIGHT - 12))
      .attr('fill', d => DIFFICULTY_SCALE(d.difficulty))
      .attr('rx', 2);

    // Problem category chips
    labels.append('g')
      .selectAll('rect')
      .data(processedCases)
      .enter()
      .append('rect')
      .attr('x', 28)
      .attr('y', (_, i) => i * CELL_HEIGHT + 6)
      .attr('width', 120)
      .attr('height', 20)
      .attr('fill', d => CATEGORY_COLORS[d.problem_category] || CATEGORY_COLORS['Other'])
      .attr('opacity', 0.2)
      .attr('rx', 4);

    labels.append('g')
      .selectAll('text')
      .data(processedCases)
      .enter()
      .append('text')
      .attr('x', 88)
      .attr('y', (_, i) => i * CELL_HEIGHT + 20)
      .attr('text-anchor', 'middle')
      .attr('font-size', '11px')
      .attr('font-weight', '500')
      .attr('fill', '#F8FAFC')
      .text(d => d.problem_category);

    // Detection glyphs
    labels.append('g')
      .selectAll('text')
      .data(processedCases)
      .enter()
      .append('text')
      .attr('x', 158)
      .attr('y', (_, i) => i * CELL_HEIGHT + 21)
      .attr('font-size', '16px')
      .attr('fill', d => {
        if (d.detection_quality.glyph === '✓') return '#10B981';
        if (d.detection_quality.glyph === '◐') return '#F59E0B';
        return '#EF4444';
      })
      .text(d => d.detection_quality.glyph);

    // Case IDs and chief complaints
    labels.append('g')
      .selectAll('text')
      .data(processedCases)
      .enter()
      .append('text')
      .attr('x', 178)
      .attr('y', (_, i) => i * CELL_HEIGHT + 16)
      .attr('font-size', '12px')
      .attr('font-weight', '600')
      .attr('font-family', 'Inter, system-ui, sans-serif')
      .attr('fill', '#F8FAFC')
      .text(d => `${d.case_id} — ${d.chief_complaint.substring(0, 20)}...`);

    labels.append('g')
      .selectAll('text')
      .data(processedCases)
      .enter()
      .append('text')
      .attr('x', 178)
      .attr('y', (_, i) => i * CELL_HEIGHT + 32)
      .attr('font-size', '10px')
      .attr('fill', '#94A3B8')
      .text(d => d.patient_demographics);

    // ========================================================================
    // RENDER COLUMN HEADERS (TOP)
    // ========================================================================

    const headers = svg.append('g')
      .attr('transform', `translate(${MARGIN.left},0)`);

    headers.append('g')
      .selectAll('text')
      .data(systems)
      .enter()
      .append('text')
      .attr('x', (_, i) => i * CELL_WIDTH + CELL_WIDTH / 2)
      .attr('y', MARGIN.top - 20)
      .attr('text-anchor', 'middle')
      .attr('font-size', '13px')
      .attr('font-weight', '600')
      .attr('fill', '#F8FAFC')
      .text(d => d);

    // System average performance (mean nDCG)
    headers.append('g')
      .selectAll('text')
      .data(systems)
      .enter()
      .append('text')
      .attr('x', (_, i) => i * CELL_WIDTH + CELL_WIDTH / 2)
      .attr('y', MARGIN.top - 6)
      .attr('text-anchor', 'middle')
      .attr('font-size', '11px')
      .attr('fill', '#94A3B8')
      .text(sysId => {
        const scores = processedCases
          .map(c => c.performances.find(p => p.system_id === sysId)?.ndcg)
          .filter((v): v is number => v !== undefined);
        const mean = scores.reduce((a, b) => a + b, 0) / scores.length;
        return `μ = ${mean.toFixed(3)}`;
      });

  }, [processedCases, systems]);

  // ==========================================================================
  // TOOLTIP LOGIC
  // ==========================================================================

  const showTooltip = (event: MouseEvent, caseData: ClinicalCase, systemId: string) => {
    if (!tooltipRef.current) return;
    const perf = caseData.performances.find(p => p.system_id === systemId);
    if (!perf) return;

    const tooltip = tooltipRef.current;
    tooltip.innerHTML = `
      <div class="text-xs font-mono text-slate-400 mb-1">${caseData.case_id}</div>
      <div class="text-sm font-semibold text-slate-50 mb-2">${systemId}</div>
      <div class="space-y-1">
        <div class="flex justify-between">
          <span class="text-slate-400">nDCG</span>
          <span class="font-semibold text-cyan-400">${perf.ndcg.toFixed(3)}</span>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400">Δ Baseline</span>
          <span class="font-semibold ${perf.delta_vs_baseline >= 0 ? 'text-green-400' : 'text-red-400'}">
            ${perf.delta_vs_baseline >= 0 ? '+' : ''}${perf.delta_vs_baseline.toFixed(3)}
          </span>
        </div>
        <div class="flex justify-between">
          <span class="text-slate-400">Rank</span>
          <span class="font-semibold text-slate-200">#${perf.rank}</span>
        </div>
      </div>
      ${perf.is_significant ? '<div class="mt-2 text-xs text-orange-400">✱ Statistically significant</div>' : ''}
    `;
    tooltip.style.display = 'block';
    tooltip.style.left = `${event.pageX + 12}px`;
    tooltip.style.top = `${event.pageY + 12}px`;
  };

  const hideTooltip = () => {
    if (tooltipRef.current) {
      tooltipRef.current.style.display = 'none';
    }
  };

  // ==========================================================================
  // DRILL-DOWN PANEL
  // ==========================================================================

  const renderDrillDown = () => {
    if (!selectedCase) return null;

    return (
      <div className="fixed top-0 right-0 w-96 h-full bg-slate-900 border-l border-slate-700 overflow-y-auto p-6 shadow-2xl">
        <div className="flex justify-between items-start mb-4">
          <h3 className="text-lg font-semibold text-slate-50">Case Details</h3>
          <button
            onClick={() => setSelectedCase(null)}
            className="text-slate-400 hover:text-slate-200 text-xl"
          >
            ×
          </button>
        </div>

        <div className="space-y-4">
          {/* Case ID and demographics */}
          <div>
            <div className="text-xs text-slate-400 uppercase tracking-wide mb-1">Case ID</div>
            <div className="text-sm font-mono text-slate-50">{selectedCase.case_id}</div>
          </div>

          <div>
            <div className="text-xs text-slate-400 uppercase tracking-wide mb-1">Patient</div>
            <div className="text-sm text-slate-200">{selectedCase.patient_demographics}</div>
          </div>

          <div>
            <div className="text-xs text-slate-400 uppercase tracking-wide mb-1">Chief Complaint</div>
            <div className="text-sm text-slate-200">{selectedCase.chief_complaint}</div>
          </div>

          {/* Difficulty and category */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <div className="text-xs text-slate-400 uppercase tracking-wide mb-1">Difficulty</div>
              <div className="flex items-center gap-2">
                <div className="h-2 w-full bg-slate-700 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full"
                    style={{
                      width: `${selectedCase.difficulty * 100}%`,
                      backgroundColor: DIFFICULTY_SCALE(selectedCase.difficulty)
                    }}
                  />
                </div>
                <span className="text-xs text-slate-300">{(selectedCase.difficulty * 100).toFixed(0)}%</span>
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-400 uppercase tracking-wide mb-1">Category</div>
              <div
                className="text-xs font-medium px-2 py-1 rounded"
                style={{
                  backgroundColor: `${CATEGORY_COLORS[selectedCase.problem_category]}33`,
                  color: CATEGORY_COLORS[selectedCase.problem_category]
                }}
              >
                {selectedCase.problem_category}
              </div>
            </div>
          </div>

          {/* Detection quality */}
          <div>
            <div className="text-xs text-slate-400 uppercase tracking-wide mb-2">Detection Quality</div>
            <div className="bg-slate-800 rounded p-3 space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-xs text-slate-400">F1 Score</span>
                <span className="text-sm font-semibold text-slate-50">{selectedCase.detection_quality.f1_score.toFixed(3)}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-xs text-slate-400">Precision</span>
                <span className="text-sm text-slate-200">{selectedCase.detection_quality.precision.toFixed(3)}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-xs text-slate-400">Recall</span>
                <span className="text-sm text-slate-200">{selectedCase.detection_quality.recall.toFixed(3)}</span>
              </div>
            </div>
          </div>

          {/* Detected codes */}
          <div>
            <div className="text-xs text-slate-400 uppercase tracking-wide mb-2">Detected Codes</div>
            <div className="space-y-2">
              {selectedCase.detected_codes.map((code, i) => (
                <div key={i} className="bg-slate-800 rounded p-2">
                  <div className="flex justify-between items-start mb-1">
                    <span className="text-xs font-mono text-cyan-400">{code.code}</span>
                    <span className={`text-xs px-1.5 py-0.5 rounded ${
                      code.severity === 'high' ? 'bg-red-500/20 text-red-400' :
                      code.severity === 'medium' ? 'bg-orange-500/20 text-orange-400' :
                      'bg-green-500/20 text-green-400'
                    }`}>
                      {code.severity}
                    </span>
                  </div>
                  <div className="text-xs text-slate-300">{code.description}</div>
                  <div className="text-xs text-slate-500 mt-1">
                    Confidence: {(code.confidence * 100).toFixed(0)}%
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* System performances */}
          <div>
            <div className="text-xs text-slate-400 uppercase tracking-wide mb-2">System Performance</div>
            <div className="space-y-1">
              {selectedCase.performances
                .sort((a, b) => b.ndcg - a.ndcg)
                .map((perf, i) => (
                  <div key={i} className="flex justify-between items-center bg-slate-800 rounded px-2 py-1.5">
                    <span className="text-xs text-slate-300">{perf.system_name}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-cyan-400">{perf.ndcg.toFixed(3)}</span>
                      {perf.is_significant && <span className="text-orange-400">✱</span>}
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      </div>
    );
  };

  // ==========================================================================
  // CONTROLS
  // ==========================================================================

  return (
    <div className={`relative ${className}`}>
      {/* Control bar */}
      <div className="flex items-center gap-4 mb-4 p-4 bg-slate-800 rounded-lg">
        <div className="flex items-center gap-2">
          <label className="text-xs text-slate-400 uppercase tracking-wide">Sort by</label>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as any)}
            className="bg-slate-700 text-slate-200 text-sm px-3 py-1.5 rounded border border-slate-600"
          >
            <option value="id">Case ID</option>
            <option value="difficulty">Difficulty</option>
            <option value="category">Category</option>
          </select>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-xs text-slate-400 uppercase tracking-wide">Filter</label>
          <select
            value={filterCategory || ''}
            onChange={(e) => setFilterCategory(e.target.value || null)}
            className="bg-slate-700 text-slate-200 text-sm px-3 py-1.5 rounded border border-slate-600"
          >
            <option value="">All Categories</option>
            {categories.map(cat => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </select>
        </div>

        <div className="ml-auto text-xs text-slate-400">
          {processedCases.length} cases × {systems.length} systems
        </div>
      </div>

      {/* SVG container with scroll */}
      <div className="overflow-auto bg-slate-950 rounded-lg border border-slate-800" style={{ maxHeight: height }}>
        <svg
          ref={svgRef}
          width={totalWidth}
          height={totalHeight}
          className="font-sans"
        />
      </div>

      {/* Tooltip */}
      <div
        ref={tooltipRef}
        className="fixed pointer-events-none bg-slate-800 border border-slate-700 rounded-lg p-3 shadow-2xl"
        style={{ display: 'none', zIndex: 1000 }}
      />

      {/* Drill-down panel */}
      {renderDrillDown()}
    </div>
  );
};

export default ClinicalRetrievalHeatmap;
