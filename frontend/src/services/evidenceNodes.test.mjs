import assert from 'node:assert/strict';
import test from 'node:test';
import { buildEvidenceNodeList, evidenceDocument, selectedProjectedNode } from './evidenceNodes.js';

test('actual findings and retrieval remain visible when embeddings are unavailable', () => {
  const result = {
    case_description: 'ข้อความเคสจริง',
    vector_space: { nodes: [], embedding_status: 'unavailable' },
    problems: [{ code: 'LOCAL_NSSI', name: 'รายงานการทำร้ายตนเอง', confidence: 0, reasoning: 'หลักฐานจริง' }],
    retrieved_docs: [{ id: 'actual-doc', rank: 1, title: 'เอกสารจริง', score: -0.2, snippet: 'เนื้อหาจริง' }],
  };
  const nodes = buildEvidenceNodeList(result);
  assert.equal(nodes.length, 3);
  assert.deepEqual(nodes.map((node) => node.type), ['query', 'problem', 'document']);
  assert.equal(nodes[0].raw_text, result.case_description);
  assert.equal(nodes[1].score, 0);
  assert.equal(nodes[2].score, -0.2);
  assert.equal(nodes[2].doc_id, 'actual-doc');
  for (const node of nodes) {
    assert.equal(node.semantic_distance_to_query, undefined);
    assert.equal(node.x, undefined);
  }
});

test('list includes every actual result even when the semantic projection is truncated', () => {
  const problems = Array.from({ length: 10 }, (_, index) => ({ code: `P${index}`, confidence: index / 10 }));
  const retrieved_docs = Array.from({ length: 9 }, (_, index) => ({ id: `doc-${index}`, rank: index + 1, score: index }));
  const nodes = buildEvidenceNodeList({
    case_description: 'เคส', problems, retrieved_docs,
    vector_space: { nodes: [{ id: 'P0', code: 'P0', type: 'problem', semantic_distance_to_query: 0.23 }] },
  });
  assert.equal(nodes.length, 20);
  assert.equal(nodes.find((node) => node.id === 'P0').semantic_distance_to_query, 0.23);
  assert.equal(nodes.find((node) => node.id === 'P1').semantic_distance_to_query, undefined);
});

test('missing scores are missing and an unanalysed case has no invented nodes', () => {
  assert.deepEqual(buildEvidenceNodeList({}), []);
  const nodes = buildEvidenceNodeList({ problems: [{ code: 'F32' }], retrieved_docs: [{ id: 'a', score: '0.7' }] });
  assert.equal(nodes.length, 2);
  assert.equal(nodes[0].score, null);
  assert.equal(nodes[1].score, null);
});

test('document identity wins over a conflicting rank and zero final score is preserved', () => {
  const retrieved_docs = [{ id: 'wrong', rank: 1 }, { id: 'correct', rank: 2, h2l_final_score: 0, score: 3 }];
  const node = { id: 'D_1', doc_id: 'correct', rank: 1, type: 'document', semantic_distance_to_query: 0.12 };
  assert.equal(evidenceDocument(node, retrieved_docs), retrieved_docs[1]);
  assert.equal(evidenceDocument({ type: 'document' }, retrieved_docs), null);
  const nodes = buildEvidenceNodeList({ retrieved_docs, vector_space: { nodes: [node] } });
  assert.equal(new Set(nodes.map((entry) => entry.id)).size, nodes.length);
  assert.equal(nodes[1].doc_id, 'correct');
  assert.equal(nodes[1].score, 0);
  assert.equal(nodes[1].semantic_distance_to_query, 0.12);
});

test('document ID zero matches exactly and a stale ID cannot transfer semantic metrics by rank', () => {
  const retrieved_docs = [{ id: 0, rank: 1, score: -0.3 }];
  const measured = { id: 'D_1', doc_id: 0, rank: 1, type: 'document', semantic_distance_to_query: 0 };
  assert.equal(evidenceDocument(measured, retrieved_docs), retrieved_docs[0]);
  assert.equal(evidenceDocument({ ...measured, doc_id: 'stale-id' }, retrieved_docs), null);
  const nodes = buildEvidenceNodeList({ retrieved_docs, vector_space: { nodes: [measured] } });
  assert.equal(nodes[0].doc_id, 0);
  assert.equal(nodes[0].score, -0.3);
  assert.equal(nodes[0].semantic_distance_to_query, 0);
  const stale = buildEvidenceNodeList({ retrieved_docs, vector_space: { nodes: [{ ...measured, doc_id: 'stale-id' }] } });
  assert.equal(stale[0].semantic_distance_to_query, undefined);
});

test('selecting a list item outside the measured projection cannot highlight another node', () => {
  const nodes = [{ id: 'query', type: 'query' }, { id: 'D_1', type: 'document' }];
  assert.equal(selectedProjectedNode(nodes, 'D_9'), null);
  assert.equal(selectedProjectedNode(nodes, 'D_1'), nodes[1]);
  assert.equal(selectedProjectedNode(nodes), nodes[1]);
  assert.equal(selectedProjectedNode([]), null);
});
