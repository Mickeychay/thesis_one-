const count = value => Number.isInteger(value) && value >= 0 ? value : null;
const decimal = (value, digits) => Number.isFinite(value) ? value.toFixed(digits) : null;
const percent = value => Number.isFinite(value) ? `${(100 * value).toFixed(2)}%` : null;
const pValue = value => Number.isFinite(value) ? value.toPrecision(3) : null;
const signed = value => Number.isFinite(value) ? `${value > 0 ? '+' : ''}${value.toFixed(4)}` : null;
const facts = values => values.map(([label, value]) => ({ label, value })).filter(fact => fact.value != null);
const columns = values => values.map(([key, label]) => ({ key, label }));
const proofStatus = (available, current) => available ? current === true ? 'current' : 'historical' : 'missing';
const matchLabel = status => status === true ? 'ตรงกับรหัสที่บันทึก' : status === false ? 'ต่างจากรหัสที่บันทึก' : 'ยังไม่มีผลตรวจ';
const strategyNames = { bm25_only: 'BM25', naive_rag: 'Dense / Naive RAG', hyde: 'HyDE', basic: 'Hybrid' };

function scopedPath(path) {
  if (typeof path !== 'string' || !path) return null;
  return path.match(/(?:^|\/)((?:data|evaluation_results)\/.*)/)?.[1] ?? path;
}

export function buildResearchEvidence(summary) {
  const inputs = summary?.data_sources ?? {};
  const split = inputs.dataset ?? {};
  const freshness = inputs.freshness ?? {};
  const retrieval = summary?.proper_eval ?? {};
  const relevance = retrieval.relevance_provenance ?? {};
  const polarity = summary?.polarity_eval ?? {};
  const research = summary?.research_evidence ?? {};
  const inference = research.retrieval_inference ?? {};
  const ablation = research.detection_ablation ?? {};
  const agreement = research.human_agreement ?? {};
  const thesis = summary?.thesis_protocol ?? {};
  const lastRun = (inputs.evaluation_progress ?? summary?.evaluation_progress)?.proper_eval;
  const activeQrels = scopedPath(relevance.qrels_path);
  const archiveQrels = [...new Set([inference.qrels_source, ablation.qrels_source].map(scopedPath))]
    .filter(path => path && path !== activeQrels)
    .map((path, index) => ({
      id: `archive-qrels-${index}`, label: 'เกณฑ์ความเกี่ยวข้องของผลย้อนหลัง', path, status: 'historical',
      timestamp: null, description: 'ป้ายระดับ query–chunk ที่ระบุไว้ใน metadata ของการทดลอง',
    }));
  const qrelsId = path => scopedPath(path) === activeQrels && activeQrels
    ? 'qrels'
    : archiveQrels.find(source => source.path === scopedPath(path))?.id;

  const dataset = {
    total: count(split.total_cases),
    train: count(split.train_count),
    test: count(split.test_count),
    affirmative: count(split.test_affirmative_cases),
    negated: count(split.test_negated_cases),
    source: scopedPath(split.source),
    updatedAt: split.dataset_updated_at ?? null,
    splitNote: split.split_ratio ?? null,
  };
  const protocol = {
    status: thesis.status ?? null,
    headline: thesis.headline_rule ?? null,
    topK: count(retrieval.top_k),
    problemSource: retrieval.problem_source ?? null,
    readiness: thesis.readiness_items ?? [],
  };
  const progress = lastRun ? {
    status: lastRun.status ?? null,
    updatedAt: lastRun.updated_at ?? null,
    source: scopedPath(lastRun.source),
    message: lastRun.error ?? null,
  } : null;

  const statuses = {
    design: proofStatus(dataset.source && dataset.test != null, split.status === 'ready'),
    rankings: proofStatus(retrieval.source, freshness.benchmark_current ?? retrieval.benchmark_current),
    qrels: proofStatus(relevance.qrels_path, (freshness.benchmark_current ?? retrieval.benchmark_current) && relevance.qrels_hash_match),
    human: proofStatus(agreement.source),
    inference: proofStatus(inference.source),
    ablation: proofStatus(ablation.source),
    polarity: proofStatus(polarity.source && polarity.total_cases != null, freshness.polarity_current ?? polarity.benchmark_current),
  };
  const sources = [
    { id: 'dataset', label: 'Ground truth และชุดทดสอบ', path: dataset.source, status: statuses.design, timestamp: dataset.updatedAt, description: 'ไฟล์รวมที่ระบุ train และ test ด้วยฟิลด์ split' },
    { id: 'rankings', label: 'ผลจัดอันดับที่บันทึกไว้', path: scopedPath(retrieval.cases_source ?? retrieval.source), status: statuses.rankings, timestamp: retrieval.timestamp, description: 'ข้อมูลระดับเคสที่นำมาคำนวณตัวชี้วัดจาก qrels' },
    { id: 'qrels', label: 'เกณฑ์ตัดสินความเกี่ยวข้อง', path: activeQrels, status: statuses.qrels, timestamp: null, description: 'ป้ายความเกี่ยวข้องระดับ query–chunk ที่ใช้ร่วมกันในตารางทดลอง retrieval' },
    { id: 'agreement', label: 'ความเห็นผู้ประเมิน', path: scopedPath(agreement.source), status: statuses.human, timestamp: null, description: 'สถิติความสอดคล้องของผู้ประเมินจากตัวอย่างคู่ query–chunk' },
    { id: 'inference', label: 'ตารางสถิติบทที่ 4', path: scopedPath(inference.source), status: statuses.inference, timestamp: inference.generated_at, description: 'ผล Wilcoxon แบบจับคู่พร้อม Holm p และขนาดอิทธิพล' },
    { id: 'ablation', label: 'ผลทดสอบ RQ1 แบบ 3 แขน', path: scopedPath(ablation.source), status: statuses.ablation, timestamp: ablation.generated_at, description: 'ผลทดสอบรายคู่จากการเปิดและปิดชั้นตรวจจับปัญหา' },
    { id: 'ablation-cases', label: 'ผล RQ1 รายเคส', path: scopedPath(ablation.source_artifact), status: proofStatus(ablation.source_artifact), timestamp: ablation.generated_at, description: 'ตารางต้นทางที่จับคู่ผลของแต่ละแขนด้วย case_id' },
    { id: 'polarity', label: 'ผลประเมิน Sentence Polarity', path: scopedPath(polarity.source), status: statuses.polarity, timestamp: polarity.timestamp, description: 'ผลประเมินการแยกประโยคยืนยันและปฏิเสธเหตุการณ์' },
    ...archiveQrels,
  ].map(source => ({ ...source, timestamp: source.timestamp ?? null }));

  const inferenceRows = (inference.pairs ?? []).flatMap(pair => Object.entries(pair.significance ?? {}).map(([metric, result]) => ({
    id: `${pair.baseline}-${metric}`,
    technique: strategyNames[pair.baseline] ?? pair.baseline,
    metric,
    rawP: pValue(result.raw_p),
    holmP: pValue(result.holm_p),
    effect: signed(result.effect_size_rank_biserial),
    result: result['significant_at_0.05'] === true ? 'มีนัยสำคัญ' : result['significant_at_0.05'] === false ? 'ยังไม่พบความแตกต่าง' : null,
  })));
  const significant = inferenceRows.filter(row => row.result === 'มีนัยสำคัญ').length;
  const inferenceByTechnique = Object.values(strategyNames).map(technique => {
    const rows = inferenceRows.filter(row => row.technique === technique);
    return rows.length ? `${technique} ${rows.filter(row => row.result === 'มีนัยสำคัญ').length}/${rows.length}` : null;
  }).filter(Boolean);
  const ablationTests = ablation.results ?? [];
  const ablationArms = new Set(ablationTests.flatMap(test => [test.reference, test.comparison]).filter(Boolean));
  const ablationRows = ablationTests.filter(test => test.metric === 'MAP').map(test => {
    const pairTests = ablationTests.filter(other => other.pair === test.pair);
    const passed = pairTests.filter(other => other.significant_holm === true).length;
    return {
      id: test.pair,
      reference: test.reference,
      comparison: test.comparison,
      deltaMap: signed(Number.isFinite(test.mean_diff) ? -test.mean_diff : null),
      holmP: pValue(test.p_holm),
      passed: `${passed}/${pairTests.length}`,
    };
  });
  const comparisonPassed = (reference, comparison, predicate) => {
    const matching = ablationTests.filter(test => test.reference === reference && test.comparison === comparison);
    return matching.length > 0 && matching.every(predicate);
  };
  const detectionSupported = ['L1-only detection', 'L1+L2 detection'].every(arm =>
    comparisonPassed('No detection', arm, test => test.significant_holm === true && test.mean_diff < 0));
  const l2Unresolved = comparisonPassed('L1-only detection', 'L1+L2 detection', test => test.significant_holm === false);
  const relevanceRows = Object.entries(agreement.inter_annotator?.pairwise ?? {}).map(([pair, result]) => ({
    id: pair, pair, kappa: decimal(result.cohen_kappa_linear, 4), agreement: percent(result.raw_agreement),
  }));
  const polarityRows = [
    ['accuracy', 'ความถูกต้องรวม', percent(polarity.accuracy), 'สัดส่วนเคสที่แยกยืนยันและปฏิเสธได้ถูกต้อง'],
    ['negation', 'ตรวจพบการปฏิเสธ', percent(polarity.negation_detection_rate), 'สัดส่วนที่ตรวจพบในกลุ่มเคสปฏิเสธจริง'],
    ['false-positive', 'อัตราผลบวกลวง', percent(polarity.false_positive_rate), 'สัดส่วนเคสยืนยันที่ถูกระบุว่าเป็นปฏิเสธ'],
    ['f1', 'Polarity F1', decimal(polarity.f1_score, 3), 'ค่าเฉลี่ยฮาร์มอนิกของ precision และ recall สำหรับการปฏิเสธ'],
  ].filter(([, , value]) => value != null).map(([id, metric, value, meaning]) => ({ id, metric, value, meaning }));
  const hashRows = [
    ['taxonomy', 'Taxonomy', freshness.taxonomy_hash_match],
    ['ground-truth', 'Ground truth', freshness.ground_truth_hash_match],
    ['qrels', 'Corpus qrels', relevance.qrels_hash_match ?? freshness.qrels_hash_match],
    ['code', 'โค้ดที่ใช้บันทึกผล', relevance.recorded_code_hashes_match ?? freshness.recorded_code_hashes_match],
  ].map(([id, item, value]) => ({ id, item, result: matchLabel(value) }));

  const topics = [
    {
      id: 'design', label: 'ระเบียบวิธี', title: 'การทดลองวัดอะไร', status: statuses.design,
      description: 'การประเมิน retrieval จับคู่ผลก่อนและหลังเพิ่ม H2L ในเคสทดสอบเดียวกัน ให้ทั้งสองฝั่งใช้เกณฑ์ความเกี่ยวข้องชุดเดียวกัน',
      facts: facts([['เคสทั้งหมด', dataset.total], ['ฝึก', dataset.train], ['ทดสอบ', dataset.test]]),
      columns: columns([['item', 'เงื่อนไข'], ['value', 'ค่าที่บันทึก']]),
      rows: [
        { id: 'detected', item: 'รหัสปัญหาที่ใช้ค้น', value: protocol.problemSource === 'detected' ? 'รหัสที่ระบบตรวจได้ (detected)' : protocol.problemSource },
        { id: 'k', item: 'จำนวนผลค้นคืนต่อเคส', value: protocol.topK },
        { id: 'affirmative', item: 'เคสทดสอบยืนยันเหตุการณ์', value: dataset.affirmative },
        { id: 'negated', item: 'เคสทดสอบปฏิเสธเหตุการณ์', value: dataset.negated },
      ].filter(row => row.value != null),
      note: dataset.splitNote?.includes('adversarial') ? 'ชุดข้อมูลกำหนดสัดส่วนเป้าหมาย 70/30 และเพิ่มเคส adversarial ในฝั่งทดสอบภายหลัง' : dataset.splitNote,
      sourceIds: ['dataset', 'rankings'],
    },
    {
      id: 'relevance', label: 'เกณฑ์ความเกี่ยวข้อง', title: 'ใครเป็นผู้ตัดสินว่าเอกสารเกี่ยวข้อง', status: statuses.qrels === 'missing' ? statuses.human : statuses.qrels,
      finding: Number.isFinite(agreement.human_vs_keyword_judge?.raw_agreement)
        ? `ผู้ประเมินให้ป้ายตรงกับเกณฑ์จับคำ ${percent(agreement.human_vs_keyword_judge.raw_agreement)} ในคู่ที่ตรวจร่วมกัน จึงต้องอ่านผลจัดอันดับควบคู่กับแหล่งที่มาของป้ายความเกี่ยวข้อง`
        : null,
      description: relevance.judgment_method === 'automated_keyword_matching'
        ? 'ผล retrieval ที่บันทึกใช้ป้ายระดับ query–chunk จากการจับคำสำคัญ ส่วนการตรวจโดยผู้ประเมินให้ข้อมูลความสอดคล้องในตัวอย่างย่อย'
        : 'เกณฑ์ความเกี่ยวข้องระบุว่าข้อความส่วนใดใช้ประกอบการตอบได้ การตรวจโดยผู้ประเมินให้ข้อมูลความสอดคล้องในตัวอย่างย่อย',
      facts: facts([['คู่ที่ผู้ประเมินให้คะแนนครบ', count(agreement.metadata?.pairs_judged_by_all)], ['Fleiss’ κ', decimal(agreement.inter_annotator?.fleiss_kappa, 4)], ['ผู้ประเมินตรงกันทั้งสามคน', percent(agreement.inter_annotator?.unanimous_rate)]]),
      columns: columns([['pair', 'คู่ผู้ประเมิน'], ['kappa', 'Cohen’s κ (linear)'], ['agreement', 'ความเห็นตรงกัน']]),
      rows: relevanceRows,
      note: count(agreement.metadata?.pool_size) != null
        ? `ผู้ประเมินตัดสินเฉพาะตัวอย่างที่เลือกจาก pool ${agreement.metadata.pool_size.toLocaleString('en-US')} คู่ ค่าสอดคล้องนี้ครอบคลุมการตัดสินความเกี่ยวข้องของเอกสารในตัวอย่างดังกล่าว`
        : null,
      sourceIds: ['qrels', 'agreement'],
    },
    {
      id: 'inference', label: 'นัยสำคัญทางสถิติ', title: 'H2L ช่วยให้การจัดอันดับดีขึ้นหรือไม่', status: statuses.inference,
      finding: inferenceByTechnique.length ? `จำนวนตัวชี้วัดที่พบความแตกต่างหลังปรับ Holm คือ ${inferenceByTechnique.join(' · ')}` : null,
      description: 'Wilcoxon signed-rank แบบสองด้าน จับคู่ตามเคส และปรับ Holm พร้อมกันทุกการทดสอบในตาราง',
      facts: facts([['จำนวนการทดสอบ', inferenceRows.length || null], ['มีนัยสำคัญหลังปรับ Holm', inferenceRows.length ? significant : null], ['เคสต่อคู่', count(inference.pairs?.[0]?.n_paired_cases)]]),
      columns: columns([['technique', 'เทคนิค'], ['metric', 'ตัวชี้วัด'], ['rawP', 'Raw p'], ['holmP', 'Holm p'], ['effect', 'Rank-biserial'], ['result', 'ผลที่เกณฑ์ 0.05']]),
      rows: inferenceRows,
      note: inferenceRows.length ? 'ค่า rank-biserial เป็นบวกเมื่อผลรายเคสเอนเข้าหา H2L ค่า Holm p สูงกว่าเกณฑ์หมายถึงหลักฐานยังไม่พอสำหรับยืนยันความแตกต่าง' : null,
      sourceIds: ['inference', qrelsId(inference.qrels_source)].filter(Boolean),
    },
    {
      id: 'ablation', label: 'แยกผล L1 และ L2', title: 'ชั้นตรวจจับช่วยส่วนใด', status: statuses.ablation,
      finding: detectionSupported && l2Unresolved
        ? 'การเปิดชั้นตรวจจับช่วยให้ผลค้นคืนดีขึ้นในชุดทดสอบนี้ ผลเพิ่มของ L2 เหนือ L1 ยังไม่ถึงเกณฑ์นัยสำคัญหลังปรับ Holm'
        : null,
      description: 'RQ1 ควบคุมตัวค้นคืน การตั้งค่า และ qrels ให้เหมือนกันทั้งสามแขน แล้วเปลี่ยนเฉพาะเงื่อนไขตรวจจับปัญหา โดยข้ามแคชของผลตรวจจับ',
      facts: facts([['เคสที่จับคู่', count(ablationTests[0]?.n_pairs)], ['การทดสอบในกลุ่ม Holm', count(ablation.family_tests)], ['แขนการทดลอง', ablationArms.size || null]]),
      columns: columns([['reference', 'เงื่อนไขอ้างอิง'], ['comparison', 'เงื่อนไขเปรียบเทียบ'], ['deltaMap', 'Δ MAP'], ['holmP', 'Holm p ของ MAP'], ['passed', 'ตัวชี้วัดที่ผ่าน Holm']]),
      rows: ablationRows,
      note: ablationRows.length ? 'Δ MAP คำนวณจากแขนเปรียบเทียบลบแขนอ้างอิง' : null,
      sourceIds: ['ablation', 'ablation-cases', qrelsId(ablation.qrels_source)].filter(Boolean),
    },
    {
      id: 'polarity', label: 'การปฏิเสธเหตุการณ์', title: 'การแยกประโยคยืนยันและปฏิเสธ', status: statuses.polarity,
      finding: Number.isFinite(polarity.negation_detection_rate) ? `ระบบตรวจพบการปฏิเสธ ${percent(polarity.negation_detection_rate)} ของเคสที่ปฏิเสธเหตุการณ์จริง` : null,
      description: 'การทดลองวัดว่า polarity gate แยกเคสปฏิเสธเหตุการณ์ได้เพียงใด และตีความเคสยืนยันเป็นเคสปฏิเสธบ่อยเพียงใด',
      facts: facts([['เคสที่ประเมิน', count(polarity.total_cases)]]),
      columns: columns([['metric', 'ตัวชี้วัด'], ['value', 'ผลที่บันทึก'], ['meaning', 'วิธีอ่านผล']]),
      rows: polarityRows,
      note: statuses.polarity === 'historical' ? 'ผลชุดนี้อ้างอิงเวอร์ชันที่ใช้ประเมินในวันที่บันทึก' : null,
      sourceIds: ['polarity', 'dataset'],
    },
    {
      id: 'readiness', label: 'ตรวจสอบรุ่นข้อมูล', title: 'ผลที่บันทึกตรวจย้อนกลับได้แค่ไหน', status: statuses.rankings,
      finding: freshness.taxonomy_hash_match === false ? 'taxonomy ของการทดลองต่างจากรุ่นปัจจุบัน จึงใช้อ้างผลตามรุ่นที่ประเมิน' : null,
      description: 'ตรวจรหัส SHA-256 ของชุดทดสอบ เกณฑ์ความเกี่ยวข้อง taxonomy และโค้ดที่ใช้บันทึกผล เพื่อกำหนดขอบเขตการอ้างอิง',
      facts: facts([['รหัสปัญหาที่รอทบทวน', Array.isArray(relevance.ground_truth_code_conflicts) ? relevance.ground_truth_code_conflicts.length : null]]),
      columns: columns([['item', 'รายการที่ตรวจ'], ['result', 'ผลตรวจ']]),
      rows: freshness.benchmark_hashes_present != null || relevance.qrels_hash_match != null ? hashRows : [],
      note: null,
      sourceIds: ['rankings', 'qrels', 'dataset'],
    },
  ];

  const status = summary == null ? 'loading' : topics.some(topic => topic.status === 'historical') ? 'historical' : topics.some(topic => topic.status === 'current') ? 'current' : 'missing';
  return { status, topics, sources, dataset, protocol, progress };
}
