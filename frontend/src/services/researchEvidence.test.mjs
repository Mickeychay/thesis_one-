import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { buildResearchEvidence } from './researchEvidence.js';

function readArchive(path) {
  const source = `evaluation_results/${path}`;
  const data = JSON.parse(readFileSync(new URL(`../../../${source}`, import.meta.url), 'utf8'));
  return { ...data, source };
}

test('Chapter 4 evidence preserves Holm significance and the recorded MAP direction', () => {
  const evidence = buildResearchEvidence({
    research_evidence: {
      retrieval_inference: readArchive('retrieval_qrels_derived_20260912/ch4_retrieval_tables.json'),
      detection_ablation: readArchive('rq1_3arms_qrels_20260913_182316/rq1_pairwise_wilcoxon_holm.json'),
      human_agreement: readArchive('relevance_judgment_agreement.json'),
    },
    data_sources: { freshness: { benchmark_current: true } },
  });
  const inference = evidence.topics.find(topic => topic.id === 'inference');
  const ablation = evidence.topics.find(topic => topic.id === 'ablation');
  const agreement = evidence.topics.find(topic => topic.id === 'relevance');

  assert.equal(evidence.status, 'historical');
  assert.equal(inference.status, 'historical');
  assert.equal(inference.rows.length, 16);
  assert.equal(inference.rows.filter(row => row.result === 'มีนัยสำคัญ').length, 11);
  assert.equal(inference.rows.filter(row => row.technique === 'HyDE' && row.holmP === '1.00').length, 4);
  assert.deepEqual(ablation.rows.map(row => row.passed), ['10/10', '10/10', '0/10']);
  assert.equal(ablation.rows[2].deltaMap, '+0.0138');
  assert.equal(agreement.facts.find(fact => fact.label === 'Fleiss’ κ').value, '0.5089');
});

test('Unavailable evidence and zero measurements are presented distinctly', () => {
  assert.equal(buildResearchEvidence(null).status, 'loading');
  assert.equal(buildResearchEvidence({}).status, 'missing');
  const evidence = buildResearchEvidence({
    polarity_eval: { source: 'zero.json', total_cases: 0, accuracy: 0, f1_score: null, benchmark_current: true },
    evaluation_progress: { proper_eval: { status: 'error', error: 'Test failure' } },
  });
  const polarity = evidence.topics.find(topic => topic.id === 'polarity');
  assert.equal(polarity.status, 'current');
  assert.equal(polarity.rows.length, 1);
  assert.equal(polarity.rows[0].value, '0.00%');
  assert.equal(evidence.progress.status, 'error');
});

test('The archived inference keeps its own qrels when active retrieval changes', () => {
  const archive = readArchive('retrieval_qrels_derived_20260912/ch4_retrieval_tables.json');
  const evidence = buildResearchEvidence({
    proper_eval: { relevance_provenance: { qrels_path: 'evaluation_results/new-qrels.json' } },
    research_evidence: { retrieval_inference: { ...archive, qrels_source: archive.source_metadata.qrels_path } },
  });
  const references = evidence.topics.find(topic => topic.id === 'inference').sourceIds;
  assert.equal(references.includes('qrels'), false);
  assert.ok(evidence.sources.some(source => references.includes(source.id) && source.path === archive.source_metadata.qrels_path));
});
