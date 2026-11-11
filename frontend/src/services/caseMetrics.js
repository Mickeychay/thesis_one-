const finite = value => typeof value === 'number' && Number.isFinite(value) ? value : null;
const ratio = value => finite(value) !== null && value >= 0 && value <= 1 ? value : null;
const count = value => Number.isInteger(value) && value >= 0 ? value : null;

const operationalDefinitions = [
  { key: 'avg_retrieval_score', label: 'คะแนนเอกสารเฉลี่ย', bounded: false, meaning: 'คะแนนดิบที่ runtime บันทึก สเกลขึ้นกับวิธีค้นคืน ไม่ใช่ relevance ที่ผู้ประเมินตัดสิน' },
  { key: 'avg_confidence', label: 'คะแนนตรวจพบของระบบ', bounded: true, meaning: 'ค่าเฉลี่ยคะแนนตรวจพบ ไม่ใช่ความน่าจะเป็นที่ผ่านการสอบเทียบหรือคะแนนสุขภาพจิต' },
  { key: 'accepted_ratio', label: 'สัดส่วนที่รับไว้', bounded: true, meaning: 'สัดส่วน candidate ที่ระบบรับไว้ ไม่ยืนยันว่าการตรวจพบถูกต้อง' },
  { key: 'filtered_ratio', label: 'สัดส่วนที่คัดออก', bounded: true, meaning: 'สัดส่วน candidate ที่ระบบคัดออก ไม่ใช่อัตราการวินิจฉัยผิด' },
];

export function caseOperationalProfile(metrics = {}, retrievedDocsCount, topK) {
  const requestedTopK = count(topK) > 0 ? topK : null;
  const returned = count(retrievedDocsCount);
  const hasGroundTruth = metrics.ground_truth_metrics_available === true;
  const definitions = hasGroundTruth && requestedTopK !== null ? [
    { key: `p_at_${requestedTopK}`, label: `P@${requestedTopK}`, bounded: true, meaning: 'Precision ที่บันทึกจากการเทียบกับ relevance judgment ของเคสนี้' },
    { key: `r_at_${requestedTopK}`, label: `R@${requestedTopK}`, bounded: true, meaning: 'Recall ที่บันทึกจากการเทียบกับชุดเอกสารอ้างอิงของเคสนี้' },
    { key: `ndcg_at_${requestedTopK}`, label: `nDCG@${requestedTopK}`, bounded: true, meaning: 'คุณภาพการจัดอันดับเทียบกับ relevance judgment ของเคสนี้' },
    { key: `f1_at_${requestedTopK}`, label: `F1@${requestedTopK}`, bounded: true, meaning: 'สมดุลระหว่าง Precision และ Recall ที่บันทึกของเคสนี้' },
  ] : hasGroundTruth ? [] : operationalDefinitions;
  const items = definitions.map(definition => ({
    ...definition,
    value: definition.bounded ? ratio(metrics[definition.key]) : finite(metrics[definition.key]),
  })).filter(item => item.value !== null);
  if (!hasGroundTruth && returned !== null && requestedTopK !== null) items.unshift({
    label: 'เอกสารที่คืน / ที่ร้องขอ',
    value: returned / requestedTopK,
    bounded: returned <= requestedTopK,
    displayValue: `${returned}/${requestedTopK}`,
    meaning: 'จำนวนผลที่คืนจริงเทียบจำนวนที่ขอ ไม่ใช่ Recall หรือความครอบคลุมหลักฐานที่เกี่ยวข้อง',
  });
  return { requestedTopK, returned, hasGroundTruth, items };
}

export function caseComparisonRows(comparison = {}) {
  return (Array.isArray(comparison.rows) ? comparison.rows : [])
    .filter(row => row && row.status !== 'unavailable' && !(Array.isArray(row.errors) && row.errors.length))
    .map(row => {
      const milliseconds = finite(row.retrieval_time_ms);
      const seconds = finite(row.retrieval_time_s) ?? finite(row.retrieval_time);
      const time = milliseconds ?? (seconds === null ? null : seconds * 1000);
      return {
        strategy: row.strategy || row.label || 'ไม่ระบุระบบ',
        docsReturned: count(row.docs_returned),
        rawScore: finite(row.avg_retrieval_score),
        confidence: ratio(row.avg_confidence),
        acceptedRatio: ratio(row.accepted_ratio),
        filteredRatio: ratio(row.filtered_ratio),
        retrievalTimeMs: time !== null && time >= 0 ? time : null,
      };
    });
}
