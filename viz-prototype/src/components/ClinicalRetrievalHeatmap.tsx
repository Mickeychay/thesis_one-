import React, { useEffect, useRef, useState, useMemo } from 'react';
import * as d3 from 'd3';
import type { HeatmapData, CaseRow, ProblemCode } from '@/types';

interface ClinicalRetrievalHeatmapProps {
  data: HeatmapData;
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

// Diverging color scale for delta: blue (improvement) → white → red (degradation)
const getDeltaColor = (delta: number): string => {
  const normalized = Math.max(-1, Math.min(1, delta / 0.3));

  if (normalized < 0) {
    // Blue gradient (improvement)
    const intensity = Math.abs(normalized);
    const r = Math.round(59 + (248 - 59) * (1 - intensity));
    const g = Math.round(130 + (248 - 130) * (1 - intensity));
    const b = Math.round(246 + (252 - 246) * (1 - intensity));
    return `rgb(${r}, ${g}, ${b})`;
  } else {
    // Red gradient (degradation)
    const intensity = normalized;
    const r = Math.round(248 + (239 - 248) * intensity);
    const g = Math.round(250 + (68 - 250) * intensity);
    const b = Math.round(252 + (68 - 252) * intensity);
    return `rgb(${r}, ${g}, ${b})`;
  }
};

// Difficulty color scale
const getDifficultyColor = (difficulty: number): string => {
  if (difficulty <= 0.33) return '#10B981';
  if (difficulty <= 0.66) return '#FB923C';
  return '#EF4444';
};

// Problem category colors
const CATEGORY_COLORS: Record<string, string> = {
  'Marital': '#EF4444',
  'Parent-child': '#3B82F6',
  'Financial': '#F59E0B',
  'Housing': '#10B981',
  'Employment': '#06B6D4',
  'Substance': '#EC4899',
  'Mental': '#8B5CF6',
  'Abuse': '#EF4444',
  'Self-harm': '#DC2626',
  'Other': '#64748B',
};

// ============================================================================
// MAIN COMPONENT
// ============================================================================

export const ClinicalRetrievalHeatmap: React.FC<ClinicalRetrievalHeatmapProps> = ({
  data,
  width = 1200,
  height = 800,
  className = '',
}) => {
  const svgRef = useRef<SVGSVGElement>(null);
  const tooltipRef = useRef<HTMLDivElement>(null);
  const [selectedCase, setSelectedCase] = useState<CaseRow | null>(null);
  const [sortBy, setSortBy] = useState<'severity' | 'category' | 'id'>('severity');
  const [filterCategory, setFilterCategory] = useState<string | null>(null);

  // Sort and filter cases
  const processedCases = useMemo(() => {
    let filtered = filterCategory
      ? data.cases.filter(c => c.metadata.problem_category === filterCategory)
      : data.cases;

    return filtered.sort((a, b) => {
      if (sortBy === 'severity') return b.metadata.severity_band - a.metadata.severity_band;
      if (sortBy === 'category') return a.metadata.problem_category.localeCompare(b.metadata.problem_category);
      return a.metadata.case_id.localeCompare(b.metadata.case_id);
    });
  }, [data.cases, sortBy, filterCategory]);

  const categories = useMemo(() =>
    Array.from(new Set(data.cases.map(c => c.metadata.problem_category))).sort(),
    [data.cases]
  );

  // Compute chart dimensions
  const chartWidth = data.systems.length * CELL_WIDTH;
  const chartHeight = processedCases.length * CELL_HEIGHT;
  const totalWidth = MARGIN.left + chartWidth + MARGIN.right;
  const totalHeight = MARGIN.top + chartHeight + MARGIN.bottom;

  useEffect(() => {
    if (!svgRef.current || processedCases.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll('*').remove();

    const g = svg.append('g')
      .attr('transform', `translate(${MARGIN.left},${MARGIN.top})`);

    // Render heatmap cells
    g.append('g')
      .selectAll('rect')
      .data(processedCases.flatMap((caseData, i) =>
        data.systems.map((sys, j) => ({ caseData, i, sys, j }))
      ))
      .enter()
      .append('rect')
      .attr('x', d => d.j * CELL_WIDTH)
      .attr('y', d => d.i * CELL_HEIGHT)
      .attr('width', CELL_WIDTH)
      .attr('height', CELL_HEIGHT)
      .attr('fill', d => {
        const perf = d.caseData.system_performances[d.sys];
        return perf ? getDeltaColor(perf.delta_vs_baseline) : '#1E293B';
      })
      .attr('stroke', '#334155')
      .attr('stroke-width', 0.5)
      .attr('rx', 2)
      .style('cursor', 'pointer')
      .on('mouseenter', function(event, d) {
        d3.select(this).attr('stroke-width', 2).attr('stroke', '#22D3EE');
        showTooltip(event as any, d.caseData, d.sys);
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
        data.systems.map((sys, j) => ({ caseData, i, sys, j }))
      ))
      .enter()
      .append('text')
      .attr('x', d => d.j * CELL_WIDTH + CELL_WIDTH / 2)
      .attr('y', d => d.i * CELL_HEIGHT + CELL_HEIGHT / 2 - 4)
      .attr('text-anchor', 'middle')
      .attr('font-size', '12px')
      .attr('font-weight', '600')
      .attr('fill', '#F8FAFC')
      .attr('pointer-events', 'none')
      .text(d => {
        const perf = d.caseData.system_performances[d.sys];
        return perf ? perf.ndcg.toFixed(2) : '—';
      });

    // Significance markers
    g.append('g')
      .selectAll('text')
      .data(processedCases.flatMap((caseData, i) =>
        data.systems.map((sys, j) => ({ caseData, i, sys, j }))
      ))
      .enter()
      .filter(d => {
        const perf = d.caseData.system_performances[d.sys];
        return perf?.is_significant;
      })
      .append('text')
      .attr('x', d => d.j * CELL_WIDTH + CELL_WIDTH / 2)
      .attr('y', d => d.i * CELL_HEIGHT + CELL_HEIGHT / 2 + 10)
      .attr('text-anchor', 'middle')
      .attr('font-size', '12px')
      .attr('fill', '#22D3EE')
      .attr('pointer-events', 'none')
      .text('★');

    // Render row labels (left side)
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
      .attr('height', d => d.metadata.difficulty_score * (CELL_HEIGHT - 12))
      .attr('fill', d => getDifficultyColor(d.metadata.difficulty_score))
      .attr('rx', 2);

    // Problem category chips
    labels.append('g')
      .selectAll('rect')
      .data(processedCases)
      .enter()
      .append('rect')
      .attr('x', 28)
      .attr('y', (_, i) => i * CELL_HEIGHT + 6)
      .attr('width', 100)
      .attr('height', 18)
      .attr('fill', d => CATEGORY_COLORS[d.metadata.problem_category] || CATEGORY_COLORS['Other'])
      .attr('opacity', 0.2)
      .attr('rx', 4);

    labels.append('g')
      .selectAll('text')
      .data(processedCases)
      .enter()
      .append('text')
      .attr('x', 78)
      .attr('y', (_, i) => i * CELL_HEIGHT + 18)
      .attr('text-anchor', 'middle')
      .attr('font-size', '10px')
      .attr('font-weight', '500')
      .attr('fill', '#F8FAFC')
      .text(d => d.metadata.problem_category.substring(0, 10));

    // Detection quality glyphs
    labels.append('g')
      .selectAll('text')
      .data(processedCases)
      .enter()
      .append('text')
      .attr('x', 138)
      .attr('y', (_, i) => i * CELL_HEIGHT + 19)
      .attr('font-size', '14px')
      .attr('fill', d => {
        if (d.detection_quality.glyph === '✓') return '#10B981';
        if (d.detection_quality.glyph === '⚠') return '#F59E0B';
        return '#EF4444';
      })
      .text(d => d.detection_quality.glyph);

    // Case IDs
    labels.append('g')
      .selectAll('text')
      .data(processedCases)
      .enter()
      .append('text')
      .attr('x', 158)
      .attr('y', (_, i) => i * CELL_HEIGHT + 16)
      .attr('font-size', '11px')
      .attr('font-weight', '600')
      .attr('fill', '#F8FAFC')
      .text(d => d.metadata.case_id);

    labels.append('g')
      .selectAll('text')
      .data(processedCases)
      .enter()
      .append('text')
      .attr('x', 158)
      .attr('y', (_, i) => i * CELL_HEIGHT + 30)
      .attr('font-size', '9px')
      .attr('fill', '#94A3B8')
      .text(d => `Severity: ${d.metadata.severity_band}`);

    // Column headers (top)
    const headers = svg.append('g')
      .attr('transform', `translate(${MARGIN.left},0)`);

    headers.append('g')
      .selectAll('text')
      .data(data.systems)
      .enter()
      .append('text')
      .attr('x', (_, i) => i * CELL_WIDTH + CELL_WIDTH / 2)
      .attr('y', MARGIN.top - 20)
      .attr('text-anchor', 'middle')
      .attr('font-size', '12px')
      .attr('font-weight', '600')
      .attr('fill', '#F8FAFC')
      .text(d => d);

  }, [processedCases, data.systems]);

  // Tooltip logic
  const showTooltip = (event: MouseEvent, caseData: CaseRow, systemId: string) => {
    if (!tooltipRef.current) return;
    const perf = caseData.system_performances[systemId];
    if (!perf) return;

    const tooltip = tooltipRef.current;
    tooltip.innerHTML = `
      <div class="text-xs font-mono text-slate-400 mb-1">${caseData.metadata.case_id}</div>
      <div class="text-sm font-semibold text-slate-50 mb-2">${systemId}</div>
      <div class="space-y-1">
        <div class="flex justify-between gap-4">
          <span class="text-slate-400">nDCG</span>
          <span class="font-semibold text-cyan-400 tabular-nums">${perf.ndcg.toFixed(3)}</span>
        </div>
        <div class="flex justify-between gap-4">
          <span class="text-slate-400">Δ Baseline</span>
          <span class="font-semibold ${perf.delta_vs_baseline >= 0 ? 'text-sky-400' : 'text-red-400'} tabular-nums">
            ${perf.delta_vs_baseline >= 0 ? '+' : ''}${perf.delta_vs_baseline.toFixed(3)}
          </span>
        </div>
        <div class="flex justify-between gap-4">
          <span class="text-slate-400">Rank</span>
          <span class="font-semibold text-slate-200">#${perf.rank_among_systems}</span>
        </div>
      </div>
      ${perf.is_significant ? '<div class="mt-2 text-xs text-cyan-400">★ Statistically significant</div>' : ''}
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

  // Drill-down panel
  const renderDrillDown = () => {
    if (!selectedCase) return null;

    return (
      <div className="fixed top-0 right-0 w-96 h-full bg-navy-800 border-l border-slate-700 overflow-y-auto scrollbar-thin p-6 shadow-2xl z-50">
        <div className="flex justify-between items-start mb-4">
          <h3 className="text-lg font-semibold text-slate-50">Case Details</h3>
          <button
            onClick={() => setSelectedCase(null)}
            className="text-slate-400 hover:text-slate-200 text-2xl leading-none focus-ring rounded"
          >
            ×
          </button>
        </div>

        <div className="space-y-4">
          {/* Case ID */}
          <div>
            <div className="text-2xs text-slate-500 uppercase tracking-wide mb-1">Case ID</div>
            <div className="text-sm font-mono text-slate-50">{selectedCase.metadata.case_id}</div>
          </div>

          {/* Narrative excerpt */}
          <div>
            <div className="text-2xs text-slate-500 uppercase tracking-wide mb-1">Narrative</div>
            <div className="text-sm text-slate-200 leading-relaxed">{selectedCase.metadata.narrative_excerpt}</div>
          </div>

          {/* Difficulty and category */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <div className="text-2xs text-slate-500 uppercase tracking-wide mb-1">Difficulty</div>
              <div className="flex items-center gap-2">
                <div className="h-2 w-full bg-slate-700 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full"
                    style={{
                      width: `${selectedCase.metadata.difficulty_score * 100}%`,
                      backgroundColor: getDifficultyColor(selectedCase.metadata.difficulty_score)
                    }}
                  />
                </div>
                <span className="text-xs text-slate-300 tabular-nums">
                  {(selectedCase.metadata.difficulty_score * 100).toFixed(0)}%
                </span>
              </div>
            </div>
            <div>
              <div className="text-2xs text-slate-500 uppercase tracking-wide mb-1">Category</div>
              <div
                className="text-xs font-medium px-2 py-1 rounded inline-block"
                style={{
                  backgroundColor: `${CATEGORY_COLORS[selectedCase.metadata.problem_category]}33`,
                  color: CATEGORY_COLORS[selectedCase.metadata.problem_category]
                }}
              >
                {selectedCase.metadata.problem_category}
              </div>
            </div>
          </div>

          {/* Detection quality */}
          <div>
            <div className="text-2xs text-slate-500 uppercase tracking-wide mb-2">Detection Quality</div>
            <div className="bg-slate-900 rounded p-3 space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-xs text-slate-400">F1 Score</span>
                <span className="text-sm font-semibold text-slate-50 tabular-nums">
                  {selectedCase.detection_quality.f1_score.toFixed(3)}
                </span>
              </div>
            </div>
          </div>

          {/* Detected codes */}
          <div>
            <div className="text-2xs text-slate-500 uppercase tracking-wide mb-2">Detected Problems</div>
            <div className="space-y-2">
              {selectedCase.detected_codes.map((code, i) => (
                <div key={i} className="bg-slate-900 rounded p-2">
                  <div className="flex justify-between items-start mb-1">
                    <span className="text-xs font-mono text-cyan-400">{code.code}</span>
                    <span className={`badge badge-severity-${code.severity}`}>
                      Sev {code.severity}
                    </span>
                  </div>
                  <div className="text-xs text-slate-300">{code.label}</div>
                  <div className="text-2xs text-slate-500 mt-1 tabular-nums">
                    Confidence: {(code.confidence * 100).toFixed(0)}%
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* System performances */}
          <div>
            <div className="text-2xs text-slate-500 uppercase tracking-wide mb-2">System Performance</div>
            <div className="space-y-1">
              {Object.entries(selectedCase.system_performances)
                .sort(([, a], [, b]) => b.ndcg - a.ndcg)
                .map(([sysId, perf], i) => (
                  <div key={i} className="flex justify-between items-center bg-slate-900 rounded px-3 py-2">
                    <span className="text-xs text-slate-300">{perf.system_name}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-cyan-400 tabular-nums">
                        {perf.ndcg.toFixed(3)}
                      </span>
                      {perf.is_significant && <span className="text-cyan-400 text-xs">★</span>}
                    </div>
                  </div>
                ))}
            </div>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className={`relative ${className}`}>
      {/* Control bar */}
      <div className="flex items-center gap-4 mb-4 p-4 bg-navy-800 rounded-lg border border-slate-700">
        <div className="flex items-center gap-2">
          <label className="text-2xs text-slate-400 uppercase tracking-wide">Sort by</label>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as any)}
            className="bg-slate-700 text-slate-200 text-sm px-3 py-1.5 rounded border border-slate-600 focus-ring"
          >
            <option value="severity">Severity</option>
            <option value="category">Category</option>
            <option value="id">Case ID</option>
          </select>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-2xs text-slate-400 uppercase tracking-wide">Filter</label>
          <select
            value={filterCategory || ''}
            onChange={(e) => setFilterCategory(e.target.value || null)}
            className="bg-slate-700 text-slate-200 text-sm px-3 py-1.5 rounded border border-slate-600 focus-ring"
          >
            <option value="">All Categories</option>
            {categories.map(cat => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </select>
        </div>

        <div className="ml-auto text-xs text-slate-400 tabular-nums">
          {processedCases.length} cases × {data.systems.length} systems
        </div>
      </div>

      {/* SVG container with scroll */}
      <div
        className="overflow-auto bg-navy-950 rounded-lg border border-slate-800 scrollbar-thin"
        style={{ maxHeight: height }}
      >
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
        className="fixed pointer-events-none bg-navy-800 border border-slate-700 rounded-lg p-3 shadow-2xl z-50"
        style={{ display: 'none' }}
      />

      {/* Drill-down panel */}
      {renderDrillDown()}
    </div>
  );
};

export default ClinicalRetrievalHeatmap;
