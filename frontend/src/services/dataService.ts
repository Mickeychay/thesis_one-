/**
 * Legacy entry points retained for callers migrating to evaluationData.js.
 * Each entry point returns the canonical artifact model with explicit metric IDs,
 * provenance, and nullable values. Network errors are propagated to the caller.
 */
export {
  fetchVisualizationData as fetchBenchmarkSummary,
  fetchVisualizationData as fetchMetricsData,
  fetchVisualizationData as fetchHeatmapData,
  fetchVisualizationData as calculateSummaryMetrics,
} from './evaluationData.js';
