import React, { useState, useMemo } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ErrorBar,
  ReferenceLine,
  Cell,
} from 'recharts';
import * as d3 from 'd3';
import type { SystemInfo, MetricData, SmallMultiplesData } from './types';

interface RetrievalMetricsSmallMultiplesProps {
  data: SmallMultiplesData;
  width?: number | string;
  height?: number;
  onDrillDown?: (metricId: string, systemId: string) => void;
}

// ============================================================================
// Custom Tooltip Component
// ============================================================================

interface CustomTooltipProps {
  active?: boolean;
  payload?: any[];
  systems: SystemInfo[];
}

const CustomTooltip: React.FC<CustomTooltipProps> = ({
  active,
  payload,
  systems,
}) => {
  if (!active || !payload || payload.length === 0) return null;

  const data = payload[0].payload;
  const system = systems.find((s) => s.id === data.systemId);

  return (
    <div className="tooltip">
      <p className="text-cyan-400 font-medium text-sm mb-1">
        {system?.name || data.systemId}
      </p>
      <p className="text-slate-100 text-xs">
        <span className="text-slate-400">Mean:</span>{' '}
        <span className="font-mono tabular-nums">{data.mean.toFixed(3)}</span>
      </p>
      {Number.isFinite(data.ci95Lower) && Number.isFinite(data.ci95Upper) && data.ci95Lower <= data.mean && data.ci95Upper >= data.mean && <p className="text-slate-100 text-xs">
        <span className="text-slate-400">95% CI:</span>{' '}
        <span className="font-mono tabular-nums">
          [{data.ci95Lower.toFixed(3)}, {data.ci95Upper.toFixed(3)}]
        </span>
      </p>}
      {data.significance && (
        <p className="text-orange-400 text-xs mt-1 font-medium">
          {data.significance}
        </p>
      )}
    </div>
  );
};

// ============================================================================
// Single Metric Panel Component
// ============================================================================

interface MetricPanelProps {
  metric: MetricData;
  systems: SystemInfo[];
  simplified: boolean;
  onDrillDown?: (metricId: string, systemId: string) => void;
}

const MetricPanel: React.FC<MetricPanelProps> = ({
  metric,
  systems,
  simplified,
  onDrillDown,
}) => {
  const [hoveredBar, setHoveredBar] = useState<string | null>(null);

  const chartData = metric.scores.map((score) => ({
    systemId: score.systemId,
    mean: score.mean,
    ci95Lower: score.ci95Lower,
    ci95Upper: score.ci95Upper,
    significance: score.significance,
    // Recharts expects distances below/above the mean, not absolute CI bounds.
    errorArray: Number.isFinite(score.ci95Lower) && Number.isFinite(score.ci95Upper) && score.ci95Lower <= score.mean && score.ci95Upper >= score.mean
      ? [score.mean - score.ci95Lower, score.ci95Upper - score.mean] : null,
  }));

  const systemColorMap = useMemo(() => {
    const map: Record<string, string> = {};
    systems.forEach((sys) => {
      map[sys.id] = sys.color;
    });
    return map;
  }, [systems]);

  return (
    <div className="card hover-lift hover:border-cyan-400 transition-all">
      {/* Header */}
      <div className="mb-3">
        <h3 className="text-slate-100 font-semibold text-sm mb-1">
          {metric.name}
        </h3>
        {!simplified && (
          <p className="text-slate-400 text-xs leading-relaxed">
            {metric.description}
          </p>
        )}
      </div>

      {/* Chart */}
      <ResponsiveContainer width="100%" height={simplified ? 180 : 220}>
        <BarChart
          data={chartData}
          margin={{ top: 10, right: 10, left: 0, bottom: 20 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />

          <XAxis
            dataKey="systemId"
            tick={{ fill: '#94A3B8', fontSize: 11 }}
            axisLine={{ stroke: '#475569' }}
          />
          <YAxis
            domain={metric.yDomain}
            tick={{ fill: '#94A3B8', fontSize: 11 }}
            axisLine={{ stroke: '#475569' }}
            tickFormatter={(val) => val.toFixed(2)}
          />

          {/* Threshold reference lines */}
          {!simplified &&
            metric.thresholds.map((thresh) => (
              <ReferenceLine
                key={thresh.value}
                y={thresh.value}
                stroke={thresh.color}
                strokeDasharray="4 4"
                strokeWidth={1.5}
                label={{
                  value: thresh.label,
                  position: 'right',
                  fill: thresh.color,
                  fontSize: 10,
                }}
              />
            ))}

          <Tooltip
            content={<CustomTooltip systems={systems} />}
            cursor={{ fill: 'rgba(56, 189, 248, 0.1)' }}
          />

          <Bar
            dataKey="mean"
            radius={[4, 4, 0, 0]}
            onMouseEnter={(data) => setHoveredBar(data.systemId)}
            onMouseLeave={() => setHoveredBar(null)}
            onClick={(data) => {
              if (onDrillDown) {
                onDrillDown(metric.id, data.systemId);
              }
            }}
            cursor="pointer"
          >
            {chartData.map((entry) => (
              <Cell
                key={entry.systemId}
                fill={systemColorMap[entry.systemId] || '#38BDF8'}
                opacity={hoveredBar === entry.systemId ? 1 : 0.85}
              />
            ))}
            {/* Error bars for 95% CI */}
            {!simplified && (
              <ErrorBar
                dataKey="errorArray"
                stroke="#F8FAFC"
                strokeWidth={1.5}
              />
            )}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      {/* Significance indicators */}
      {!simplified && (
        <div className="mt-2 flex flex-wrap gap-2">
          {metric.scores
            .filter((s) => s.significance && s.significance !== 'ns')
            .map((score) => {
              const sys = systems.find((s) => s.id === score.systemId);
              return (
                <div
                  key={score.systemId}
                  className="badge badge-severity-4"
                >
                  {sys?.name}: {score.significance}
                </div>
              );
            })}
        </div>
      )}
    </div>
  );
};

// ============================================================================
// Main Component: Small Multiples Grid
// ============================================================================

export const RetrievalMetricsSmallMultiples: React.FC<
  RetrievalMetricsSmallMultiplesProps
> = ({ data, onDrillDown }) => {
  const [simplified, setSimplified] = useState(false);

  return (
    <div className="w-full bg-navy-900 p-6 rounded-xl border border-slate-700">
      {/* Header with toggle */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-slate-100 text-xl font-bold mb-1">
            Retrieval System Performance
          </h2>
          <p className="text-slate-400 text-sm">
            Comparative metrics across {data.systems.length} systems ·{' '}
            {data.metrics.length} evaluation dimensions
          </p>
        </div>

        {/* Simplified view toggle */}
        <button
          onClick={() => setSimplified(!simplified)}
          className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-600 text-slate-100 text-sm font-medium transition-all focus-ring"
        >
          {simplified ? '📊 Show Details' : '📉 Simplify'}
        </button>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-3 mb-6 pb-4 border-b border-slate-700">
        {data.systems.map((system) => (
          <div key={system.id} className="flex items-center gap-2">
            <div
              className="w-3 h-3 rounded"
              style={{ backgroundColor: system.color }}
            />
            <span className="text-slate-300 text-sm font-medium">
              {system.name}
            </span>
          </div>
        ))}
      </div>

      {/* Small Multiples Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {data.metrics.map((metric) => (
          <MetricPanel
            key={metric.id}
            metric={metric}
            systems={data.systems}
            simplified={simplified}
            onDrillDown={onDrillDown}
          />
        ))}
      </div>

      {/* Footer note */}
      <div className="mt-6 pt-4 border-t border-slate-700 text-slate-500 text-xs">
        <p>
          Error bars show 95% confidence intervals. Click any bar to drill down
          into individual cases.
          {!simplified && ' Dashed lines indicate clinical thresholds.'}
        </p>
      </div>
    </div>
  );
};

export default RetrievalMetricsSmallMultiples;
