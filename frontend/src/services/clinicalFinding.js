import { recordedNumber } from '../utils/recordedMetrics.js';

export function taxonomyWeight(problem = {}) {
  const value = recordedNumber(problem.severity);
  return Number.isInteger(value) && value >= 1 && value <= 5 ? value : null;
}

export function detectorScore(problem = {}) {
  const value = recordedNumber(problem.confidence);
  return value !== null && value >= 0 && value <= 1 ? value : null;
}

export function lexicalEvidenceCount(evidence) {
  if (!Array.isArray(evidence?.matched_keywords) || !Array.isArray(evidence?.matched_name_terms)) return null;
  return evidence.matched_keywords.length + evidence.matched_name_terms.length;
}

export function codingPresentation(problem = {}) {
  const system = problem.coding_system || (String(problem.code || '').startsWith('LOCAL_') ? 'local' : null);
  const labels = {
    local: 'แนวคิดภายในระบบ · ไม่ใช่ ICD',
    WHO_ICD10: 'อ้างอิง WHO ICD-10',
    WHO_ICD10_range: 'ช่วงหมวด WHO ICD-10',
    'ICD-10': 'อ้างอิง ICD-10',
    social_work_taxonomy: 'รหัสอนุกรมวิธานสังคมสงเคราะห์',
  };
  const fallback = system === 'local'
    ? 'รหัสนี้ใช้จัดกลุ่มประเด็นที่ต้องทบทวนภายในระบบ ไม่ใช่รหัสวินิจฉัย ICD'
    : problem.code_scope === 'category_range' || system === 'WHO_ICD10_range'
      ? 'เป็นช่วงหมวดอ้างอิง ไม่ใช่รหัสวินิจฉัยเฉพาะราย'
      : 'การเชื่อมโยงรหัสจากข้อความยังไม่ยืนยันการวินิจฉัย ผู้ปฏิบัติงานต้องทบทวนหลักฐานและบริบท';
  return { system, label: labels[system] || 'ยังไม่ระบุระบบรหัส', note: problem.coding_note || fallback };
}
