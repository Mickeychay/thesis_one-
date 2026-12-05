/** Keep assessment results separate from recorded evaluation artifacts. */
export function visualizationContext(search = '', hasCurrentResult = false) {
  const params = new URLSearchParams(search);
  const savedScope = params.get('vizScope');
  const scope = savedScope === 'case' ? 'case'
    : ['overall', 'research', 'benchmark'].includes(savedScope) ? 'overall'
      : hasCurrentResult ? 'case' : 'overall';
  const rawOverall = params.get('vizOverall');
  const overallView = savedScope === 'benchmark' || rawOverall === 'metrics'
    ? 'metrics'
    : rawOverall === 'task-lab'
      ? 'task-lab'
      : 'comparison';
  return { scope, overallView };
}

/** No research artifact or aggregate is a fallback for this response. */
export function currentCaseComparison(result) {
  const comparison = result?.case_comparison;
  if (!Array.isArray(comparison?.rows)) return null;
  const strategies = [comparison.baseline_strategy, comparison.enhanced_strategy];
  const knownPair = Object.entries({
    bm25: ['bm25_only', 'h2l-bm25'],
    dense: ['naive_rag', 'h2l-naive_rag'],
    hyde: ['hyde', 'h2l-hyde'],
    hybrid: ['basic', 'h2l-hybrid'],
  }).find(([, pair]) => pair.every((strategy, index) => strategy === strategies[index]));
  if (!knownPair || (comparison.family && comparison.family !== knownPair[0])) return null;
  const recorded = (value) => typeof value === 'number' && Number.isFinite(value) && value >= 0 ? value : null;
  const rows = strategies.map((strategy, index) => {
    const matching = comparison.rows.filter((entry) => entry?.strategy === strategy);
    const row = matching.length === 1 ? matching[0] : null;
    const available = Boolean(row) && !(Array.isArray(row.errors) ? row.errors.length : row.errors);
    const docs = available ? recorded(row.docs_returned) : null;
    return {
      id: strategy,
      name: index ? 'H2L' : 'Baseline',
      detail: strategy,
      documents: docs !== null && Number.isInteger(docs) ? docs : null,
      time: available ? recorded(row.retrieval_time_ms) : null,
      available,
    };
  });
  const topK = recorded(comparison.top_k);
  return { family: knownPair[0], topK: Number.isInteger(topK) && topK > 0 ? topK : null, rows };
}
