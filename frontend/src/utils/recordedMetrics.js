export function recordedNumber(value) {
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

export function pairMetricValue(pair, role, metric) {
  const cutoff = metric.match(/^(nDCG|P|R|F1)@(\d+)$/);
  if (cutoff) return recordedNumber(pair?.[`${role}_${cutoff[1].toLowerCase()}_at_${cutoff[2]}`]);
  if (metric === 'MAP') return recordedNumber(pair?.[`${role}_map`] ?? pair?.[`${role}_quality`]);
  if (metric === 'MRR') return recordedNumber(pair?.[`${role}_mrr`]);
  return null;
}
