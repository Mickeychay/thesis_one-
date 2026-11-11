import { colors, chartTheme } from '../styles/tokens';

/**
 * useChartTheme - Returns chart styling configuration
 * Compatible with Recharts and D3
 */
export function useChartTheme() {
  return {
    // Color scales
    colors: {
      categorical: chartTheme.categorical,
      sequential: chartTheme.sequential,
      diverging: chartTheme.diverging,
    },

    // Recharts theme
    recharts: {
      cartesianGrid: {
        stroke: chartTheme.grid.stroke,
        strokeWidth: chartTheme.grid.strokeWidth,
        strokeDasharray: chartTheme.grid.strokeDasharray,
      },
      xAxis: {
        stroke: chartTheme.axis.stroke,
        tick: { fill: chartTheme.axis.tick, fontSize: 12 },
        axisLine: { stroke: chartTheme.axis.stroke },
      },
      yAxis: {
        stroke: chartTheme.axis.stroke,
        tick: { fill: chartTheme.axis.tick, fontSize: 12 },
        axisLine: { stroke: chartTheme.axis.stroke },
      },
      tooltip: {
        contentStyle: {
          backgroundColor: chartTheme.tooltip.background,
          border: `1px solid ${chartTheme.tooltip.border}`,
          borderRadius: 8,
          padding: 12,
          color: chartTheme.tooltip.text,
        },
        cursor: {
          fill: colors.interactive.hover.background,
        },
      },
      legend: {
        wrapperStyle: {
          color: colors.text.secondary,
          fontSize: 14,
        },
      },
    },

    // D3 theme
    d3: {
      background: colors.background.base,
      text: colors.text.secondary,
      grid: chartTheme.grid.stroke,
      axis: chartTheme.axis.stroke,
    },

    // Helper functions
    getColor: (index: number) => {
      return chartTheme.categorical[index % chartTheme.categorical.length];
    },

    getSystemColor: (systemId: string) => {
      const colorMap: Record<string, string> = {
        'baseline': colors.neutral[400],
        'h2l-hybrid': colors.primary.cyan,
        'h2l-bm25': colors.primary.amber,
        'h2l-naive_rag': colors.primary.blue,
        'h2l-hyde': colors.primary.purple,
      };
      return colorMap[systemId] || chartTheme.categorical[0];
    },

    getDivergingColor: (value: number, min: number = -1, max: number = 1) => {
      // Map value to diverging color scale
      const normalized = (value - min) / (max - min);
      const index = Math.floor(normalized * (chartTheme.diverging.length - 1));
      return chartTheme.diverging[Math.max(0, Math.min(index, chartTheme.diverging.length - 1))];
    },
  };
}
