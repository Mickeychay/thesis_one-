/**
 * Heatmaps use recorded per-case evaluation values from the paired artifact.
 * The canonical result includes source and warnings; no score can be inferred
 * from the ground-truth narrative, problem count, or case complexity.
 */
import { fetchVisualizationData } from './evaluationData.js';

export type HeatmapData = Awaited<ReturnType<typeof fetchVisualizationData>>;
export type HeatmapCase = HeatmapData['cases'][number];

// Retained solely for the disconnected prototype generator's type import.
export interface SystemPerformance {
  system_name: string;
  ndcg: number;
  map?: number;
  mrr?: number;
  delta_vs_baseline: number;
  rank_among_systems: number;
  is_significant: boolean;
}

export const loadHeatmapData = fetchVisualizationData;

/** Always reload so a new evaluation cannot be masked by a stale local cache. */
export async function getHeatmapData(): Promise<HeatmapData> {
  return fetchVisualizationData();
}
