import test from 'node:test';
import assert from 'node:assert/strict';
import { matchesAnalysisInputs } from '../src/utils/analysisIdentity.js';
const analyzed = { caseText: 'ข้อความเคส', spanSignature: '[]', strategy: 'h2l-hybrid', enableL2: true, l2Model: 'model-a', topK: 15 };
test('unchanged analysis inputs remain reviewable', () => assert.equal(matchesAnalysisInputs({ ...analyzed, caseText: ' ข้อความเคส ' }, analyzed), true));
for (const [key, value] of Object.entries({ caseText: 'เคสอื่น', spanSignature: '[1]', strategy: 'h2l-hyde', enableL2: false, l2Model: 'model-b', topK: 20 })) {
  test(`changing ${key} invalidates saved analysis and review actions`, () => assert.equal(matchesAnalysisInputs({ ...analyzed, [key]: value }, analyzed), false));
}
