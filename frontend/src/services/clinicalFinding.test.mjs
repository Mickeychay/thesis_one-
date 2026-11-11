import assert from 'node:assert/strict';
import test from 'node:test';
import { codingPresentation, detectorScore, lexicalEvidenceCount, taxonomyWeight } from './clinicalFinding.js';

test('missing and invalid clinical system quantities never become low severity or zero confidence', () => {
  for (const value of [undefined, null, '', '4', 0, 6, 2.5, NaN]) assert.equal(taxonomyWeight({ severity: value }), null);
  assert.equal(taxonomyWeight({ severity: 4 }), 4);
  for (const value of [undefined, null, '', '0.8', -1, 2, Infinity]) assert.equal(detectorScore({ confidence: value }), null);
  assert.equal(detectorScore({ confidence: 0 }), 0);
});

test('local concepts and category ranges cannot be presented as individual ICD diagnoses', () => {
  const local = codingPresentation({ code: 'LOCAL_NSSI' });
  assert.equal(local.system, 'local');
  assert.match(local.label, /ไม่ใช่ ICD/);
  assert.match(local.note, /ไม่ใช่รหัสวินิจฉัย/);
  const range = codingPresentation({ code: 'F32-F33', coding_system: 'WHO_ICD10_range' });
  assert.match(range.label, /ช่วงหมวด/);
  assert.match(range.note, /ไม่ใช่รหัสวินิจฉัยเฉพาะราย/);
  const clinical = codingPresentation({ code: 'F32', coding_system: 'WHO_ICD10', coding_note: 'ต้นทางกำหนดให้ทบทวนอาการและระยะเวลา' });
  assert.equal(clinical.note, 'ต้นทางกำหนดให้ทบทวนอาการและระยะเวลา');
  assert.match(codingPresentation({ code: 'F32' }).label, /ยังไม่ระบุ/);
});

test('lexical evidence counts use actual recorded arrays and preserve missing counts', () => {
  assert.equal(lexicalEvidenceCount(null), null);
  assert.equal(lexicalEvidenceCount({ matched_keywords: ['หนึ่ง'] }), null);
  assert.equal(lexicalEvidenceCount({ matched_keywords: [], matched_name_terms: [] }), 0);
  assert.equal(lexicalEvidenceCount({ matched_keywords: ['หนึ่ง', 'สอง'], matched_name_terms: ['สาม'] }), 3);
});
