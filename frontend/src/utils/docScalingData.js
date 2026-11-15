const recordedNumber = (value) => typeof value === 'number' && Number.isFinite(value) ? value : null;

// The retrieval run size and the metric cutoff must refer to the same K.
// Missing artifact values remain missing; null must never become a measured zero.
export function getDocScalingPoint(runs, source, metric, k) {
  const run = (Array.isArray(runs) ? runs : []).find((entry) => (
    entry?.problem_source === source && Number(entry.top_k) === k
  ));
  const rows = Array.isArray(run?.rows) ? run.rows : [];
  const key = metric === 'MAP' || metric === 'MRR' ? metric : `${metric}@${k}`;
  const h2l = recordedNumber(rows.find((row) => row?.strategy === 'h2l-hybrid')?.[key]);
  const base = recordedNumber(rows.find((row) => row?.strategy === 'basic')?.[key]);
  const unavailable = h2l === null || base === null;
  const delta = unavailable ? null : h2l - base;
  const pct = unavailable || base === 0 ? null : delta / base * 100;

  return { topK: k, h2l, base, delta, pct, unavailable };
}
