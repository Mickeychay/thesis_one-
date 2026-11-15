export function isDegradedAnalysis(result) {
  return Boolean(result && (
    result.status === 'degraded'
    || result.strategy_fallback
    || result.detection_info?.l2_degraded
    || result.retrieval_trace?.errors?.length
  ));
}
