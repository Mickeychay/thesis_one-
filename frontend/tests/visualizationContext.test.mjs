import assert from 'node:assert/strict';
import test from 'node:test';
import { currentCaseComparison, visualizationContext } from '../src/utils/visualizationContext.js';

test('current assessment is the default when its fresh result is available', () => {
  assert.deepEqual(visualizationContext('', true), { scope: 'case', overallView: 'comparison' });
  assert.deepEqual(visualizationContext('', false), { scope: 'overall', overallView: 'comparison' });
});

test('historical research and benchmark bookmarks remain within overall evaluation', () => {
  assert.deepEqual(visualizationContext('?vizScope=research', true), { scope: 'overall', overallView: 'comparison' });
  assert.deepEqual(visualizationContext('?vizScope=benchmark', true), { scope: 'overall', overallView: 'metrics' });
  assert.deepEqual(visualizationContext('?vizScope=overall&vizOverall=metrics'), { scope: 'overall', overallView: 'metrics' });
});

test('explicit current case never changes to overall when a fresh result is missing', () => {
  assert.deepEqual(visualizationContext('?vizScope=case&vizOverall=metrics'), { scope: 'case', overallView: 'metrics' });
});

test('current case comparison uses only the paired runtime response', () => {
  const result = {
    evaluation_summary: { baseline: { docs_returned: 999 } },
    case_comparison: {
      family: 'bm25', top_k: 15, baseline_strategy: 'bm25_only', enhanced_strategy: 'h2l-bm25',
      rows: [
        { strategy: 'h2l-bm25', docs_returned: 8, retrieval_time_ms: 302.4, errors: [] },
        { strategy: 'bm25_only', docs_returned: 11, retrieval_time_ms: 81.2, errors: [] },
      ],
    },
  };
  assert.deepEqual(currentCaseComparison(result), {
    family: 'bm25', topK: 15,
    rows: [
      { id: 'bm25_only', name: 'Baseline', detail: 'bm25_only', documents: 11, time: 81.2, available: true },
      { id: 'h2l-bm25', name: 'H2L', detail: 'h2l-bm25', documents: 8, time: 302.4, available: true },
    ],
  });
  assert.equal(currentCaseComparison({ evaluation_summary: result.evaluation_summary }), null);
  assert.equal(currentCaseComparison(null), null);
});

test('a failed paired retrieval is missing data rather than a successful zero', () => {
  const comparison = currentCaseComparison({ case_comparison: {
    baseline_strategy: 'basic', enhanced_strategy: 'h2l-hybrid',
    rows: [{ strategy: 'basic', docs_returned: 0, retrieval_time_ms: 9, errors: ['Unavailable'] }],
  } });
  assert.deepEqual(comparison.rows.map((row) => [row.documents, row.time, row.available]), [[null, null, false], [null, null, false]]);
});

test('runtime counts and times preserve genuine zero but reject invalid values', () => {
  const comparison = currentCaseComparison({ case_comparison: {
    baseline_strategy: 'basic', enhanced_strategy: 'h2l-hybrid',
    rows: [
      { strategy: 'basic', docs_returned: 0, retrieval_time_ms: 0 },
      { strategy: 'h2l-hybrid', docs_returned: 2.5, retrieval_time_ms: -1 },
    ],
  } });
  assert.deepEqual(comparison.rows.map((row) => [row.documents, row.time]), [[0, 0], [null, null]]);
});

test('cross-family or mislabeled strategies cannot become a current-case pair', () => {
  const wrongPair = { baseline_strategy: 'basic', enhanced_strategy: 'h2l-bm25', rows: [] };
  const wrongFamily = { baseline_strategy: 'basic', enhanced_strategy: 'h2l-hybrid', family: 'bm25', rows: [] };
  assert.equal(currentCaseComparison({ case_comparison: wrongPair }), null);
  assert.equal(currentCaseComparison({ case_comparison: wrongFamily }), null);
  assert.equal(currentCaseComparison({ case_comparison: { baseline_strategy: 'basic', enhanced_strategy: 'basic', rows: [] } }), null);
});

test('duplicate runtime strategy rows are ambiguous rather than silently selecting one', () => {
  const comparison = currentCaseComparison({ case_comparison: {
    baseline_strategy: 'basic', enhanced_strategy: 'h2l-hybrid',
    rows: [
      { strategy: 'basic', docs_returned: 12, retrieval_time_ms: 10 },
      { strategy: 'basic', docs_returned: 9, retrieval_time_ms: 20 },
      { strategy: 'h2l-hybrid', docs_returned: 8, retrieval_time_ms: 30 },
    ],
  } });
  assert.deepEqual(comparison.rows.map((row) => [row.documents, row.time, row.available]), [[null, null, false], [8, 30, true]]);
});
