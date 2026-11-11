import { recordedNumber } from '../utils/recordedMetrics.js';

export function selectedProjectedNode(nodes = [], selectedNodeId = '') {
  if (selectedNodeId) return nodes.find((node) => node.id === selectedNodeId) || null;
  return nodes.find((node) => node.type !== 'query') || nodes[0] || null;
}

export function evidenceDocument(node, documents = []) {
  if (node?.type !== 'document') return null;
  if (node.doc_id !== undefined && node.doc_id !== null) {
    const match = documents.find((document) => document.id !== undefined && document.id !== null
      && String(document.id) === String(node.doc_id));
    if (match) return match;
    const rank = recordedNumber(node.rank);
    return rank === null ? null : documents.find((document) => document.id === undefined || document.id === null
      ? recordedNumber(document.rank) === rank : false) || null;
  }
  const rank = recordedNumber(node.rank);
  return rank === null ? null : documents.find((document) => recordedNumber(document.rank) === rank) || null;
}

export function buildEvidenceNodeList(result = {}) {
  const projectedNodes = Array.isArray(result.vector_space?.nodes) ? result.vector_space.nodes : [];
  const nodes = [];
  const query = projectedNodes.find((node) => node.type === 'query');
  const caseText = result.case_description || query?.raw_text;
  if (caseText) nodes.push({ ...query, id: query?.id || 'query', type: 'query', label: 'ข้อความเคส', raw_text: caseText });

  if (Array.isArray(result.problems)) {
    result.problems.forEach((problem, index) => {
      const code = problem.code === undefined || problem.code === null ? '' : String(problem.code);
      const projected = projectedNodes.find((node) => node.type === 'problem' && code
        && (String(node.code || '') === code || String(node.id) === code));
      nodes.push({
        ...projected,
        id: projected?.id || code || `problem-${index + 1}`,
        type: 'problem', code,
        label: [code, problem.name].filter(Boolean).join(' '),
        raw_text: problem.reasoning || '',
        explanation: problem.reasoning || '',
        matched_keywords: Array.isArray(problem.matched_keywords) ? problem.matched_keywords : [],
        score: recordedNumber(problem.confidence),
      });
    });
  } else nodes.push(...projectedNodes.filter((node) => node.type === 'problem'));

  if (Array.isArray(result.retrieved_docs)) {
    const usedIds = new Set(nodes.map((node) => node.id));
    result.retrieved_docs.forEach((document, index) => {
      const projected = projectedNodes.find((node) => evidenceDocument(node, result.retrieved_docs) === document);
      const score = ['h2l_final_score', 'final_score', 'score']
        .map((key) => recordedNumber(document[key])).find((value) => value !== null) ?? null;
      const fallbackId = `D_${index + 1}`;
      let id = projected?.id || (projectedNodes.some((node) => node.id === fallbackId) ? `document-${index + 1}` : fallbackId);
      if (usedIds.has(id)) id = `document-${index + 1}`;
      usedIds.add(id);
      nodes.push({
        ...projected,
        id,
        type: 'document', doc_id: document.id,
        rank: recordedNumber(document.rank),
        label: document.title || document.source || String(document.id ?? ''),
        raw_text: document.snippet || document.content || '',
        source: document.source, explanation: document.reason || '', score,
      });
    });
  } else nodes.push(...projectedNodes.filter((node) => node.type === 'document'));
  return nodes;
}
