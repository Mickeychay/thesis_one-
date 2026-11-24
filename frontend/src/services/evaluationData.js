/** Recorded evaluation artifacts are the only source for this dashboard. */
const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const finiteNumber = value => typeof value === 'number' && Number.isFinite(value) ? value : null;
const sampleCount = value => Number.isInteger(value) && value >= 0 ? value : null;
const textOrNull = value => typeof value === 'string' && value.trim() ? value : null;
const booleanOrNull = value => typeof value === 'boolean' ? value : null;
const categoryLabel = value => Array.isArray(value) ? value.map(textOrNull).filter(Boolean).join(', ') || null : textOrNull(value);

export function metricDefinition(id) {
  const common = { id, label: id, bounded: true, domain: [0, 1], unit: 'score', direction: 'higher' };
  if (id === 'MAP') return {
    ...common, caseLabel: 'AP',
    description: 'ค่าเฉลี่ย Average Precision ของรายการหลักฐานที่ค้นคืนในแต่ละเคส',
    formula: 'AP = Σᵢ P@i × 1[relᵢ > 0] / R; MAP = ค่าเฉลี่ย AP; evaluator กำหนด AP = 0 เมื่อ R = 0',
    interpretation: 'ยิ่งสูงยิ่งจัดหลักฐานที่เกี่ยวข้องไว้ต้นรายการได้ดี ต้องอ่านร่วมกับที่มาของ relevance และตัวหาร R',
  };
  if (id === 'MRR') return {
    ...common, caseLabel: 'RR',
    description: 'ค่าเฉลี่ยส่วนกลับของอันดับหลักฐานที่เกี่ยวข้องชิ้นแรก',
    formula: 'RR = 1 / อันดับหลักฐานที่เกี่ยวข้องชิ้นแรก (ไม่พบ = 0); MRR = ค่าเฉลี่ย RR',
    interpretation: 'ยิ่งสูงยิ่งพบหลักฐานที่เกี่ยวข้องเร็ว ค่าเฉลี่ยไม่ใช่อันดับของเคสใดเคสหนึ่ง',
  };
  const cutoff = id.match(/^(nDCG|P|R|F1)@(\d+)$/);
  if (cutoff) {
    const [, kind, k] = cutoff;
    const definitions = {
      nDCG: {
        description: `คุณภาพการเรียงหลักฐาน ${k} อันดับแรก ตามระดับความเกี่ยวข้อง`,
        formula: `DCG@${k} = Σᵢ₌₁…${k} (2^relᵢ − 1) / log₂(i + 1); nDCG@${k} = DCG@${k} / IDCG@${k}; evaluator กำหนด 0 เมื่อ IDCG = 0`,
        interpretation: 'ยิ่งสูงยิ่งใกล้การจัดอันดับอุดมคติของชุดเอกสารที่ใช้ตัดสิน ต้องตรวจว่า IDCG มาจากทั้งคลังหรือเฉพาะผลที่ค้นคืน',
      },
      P: {
        description: `สัดส่วนหลักฐานที่เกี่ยวข้องในผลค้นคืน ${k} อันดับแรก`,
        formula: `P@${k} = จำนวนเอกสาร rel > 0 ใน top ${k} / min(${k}, จำนวนเอกสารที่ค้นคืน); กำหนด 0 เมื่อไม่มีผลค้นคืน`,
        interpretation: 'ยิ่งสูงยิ่งมีหลักฐานที่เกี่ยวข้องในส่วนต้นมาก สูตรของ evaluator ใช้จำนวนที่คืนจริงเมื่อมีเอกสารน้อยกว่า k',
      },
      R: {
        description: `สัดส่วนหลักฐานที่เกี่ยวข้องที่พบใน ${k} อันดับแรก เทียบกับตัวหาร R`,
        formula: `R@${k} = จำนวนเอกสาร rel > 0 ใน top ${k} / จำนวนเอกสารที่เกี่ยวข้องในชุดอ้างอิง; กำหนด 0 เมื่อตัวหารเป็น 0`,
        interpretation: 'ยิ่งสูงยิ่งครอบคลุมชุดอ้างอิงมาก หากเป็น retrieved_only ค่านี้ไม่ใช่ recall ของทั้งคลัง',
      },
      F1: {
        description: `ค่าเฉลี่ยฮาร์มอนิกของ Precision และ Recall ที่ ${k} อันดับแรกต่อเคส`,
        formula: `F1@${k} = 2 × P@${k} × R@${k} / (P@${k} + R@${k}); ใช้ 0 เมื่อผลรวมเป็น 0`,
        interpretation: 'อ่านร่วมกับ Precision, Recall และชุดอ้างอิง ค่าเฉลี่ย F1 ต่อเคสไม่เท่ากับ F1 ที่คำนวณจากค่าเฉลี่ย P และ R',
      },
    };
    return { ...common, caseLabel: id, ...definitions[kind] };
  }
  if (id === 'retrieval_time') return {
    ...common, label: 'เวลา retrieval', bounded: false, domain: null, unit: 'seconds', direction: 'lower', caseLabel: 'เวลา retrieval',
    description: 'เวลาค้นคืนที่ evaluator บันทึก หน่วยวินาที',
    formula: 'ค่าเฉลี่ยเวลาที่บันทึกของการค้นคืนแต่ละครั้ง',
    interpretation: 'ค่าน้อยหมายถึงค้นคืนเร็วกว่าในสภาพแวดล้อมการทดลองนั้น ไม่ใช่ความแม่นยำหรือเวลาบริการทั้งหมด',
  };
  return null;
}

function recordedMetric(value, definition, warnings) {
  if (value === undefined || value === null) return null;
  const number = finiteNumber(value);
  if (number === null || number < 0 || (definition.bounded && number > 1)) {
    warnings.add(`พบค่าที่ไม่ใช่ตัวเลขหรืออยู่นอกช่วงของ ${definition.id}; แสดงเป็นไม่มีข้อมูลแทนการปรับค่า`);
    return null;
  }
  return number;
}

const legacyMetricKeys = { map: 'MAP', mrr: 'MRR', p_at_5: 'P@5', r_at_5: 'R@5', ndcg_at_5: 'nDCG@5', retrieval_time: 'retrieval_time' };

function legacyAggregates(rows) {
  const aggregates = {};
  for (const row of rows) {
    if (!textOrNull(row?.strategy)) continue;
    aggregates[row.strategy] = {};
    for (const [key, id] of Object.entries(legacyMetricKeys)) {
      // The older endpoint's `cases` field comes only from aggregates.MAP.n.
      if (Object.hasOwn(row, key)) aggregates[row.strategy][id] = { mean: row[key], n: id === 'MAP' ? row.cases : null };
    }
  }
  return aggregates;
}

export function normalizeEvaluationData(payload) {
  if (!isObject(payload) || !['success', 'missing'].includes(payload.status) || !isObject(payload.data)) {
    throw new Error('รูปแบบ evaluation artifact ไม่ถูกต้อง ไม่สามารถแสดงผลการประเมินได้');
  }
  const data = payload.data;
  if (!isObject(data.aggregates) && !Array.isArray(data.strategies)) {
    throw new Error('evaluation artifact ไม่มีข้อมูล aggregates หรือ strategies');
  }
  const rawAggregates = isObject(data.aggregates) ? data.aggregates : legacyAggregates(data.strategies);
  const perStrategy = isObject(data.per_strategy) ? data.per_strategy : {};
  const metadata = isObject(data.metadata) ? data.metadata : {};
  const qrelsMetadata = isObject(metadata.qrels_metadata) ? metadata.qrels_metadata : {};
  const rawRelevance = isObject(data.relevance_provenance) ? data.relevance_provenance : {};
  const rawMetricContract = isObject(data.metric_contract) ? data.metric_contract : {};
  const relevance = {
    artifactKind: textOrNull(rawRelevance.artifact_kind),
    method: textOrNull(rawRelevance.judgment_method) || textOrNull(rawRelevance.method) || textOrNull(metadata.judgment_method) || textOrNull(qrelsMetadata.judgment_method),
    label: textOrNull(rawRelevance.judgment_label) || textOrNull(rawRelevance.label) || textOrNull(metadata.judgment_label),
    qrelsPath: textOrNull(rawRelevance.qrels_path) || textOrNull(metadata.qrels_path),
    qrelsHash: textOrNull(rawRelevance.qrels_sha256) || textOrNull(rawRelevance.hash) || textOrNull(metadata.qrels_sha256),
    actualQrelsHash: textOrNull(rawRelevance.qrels_actual_sha256),
    hashMatch: booleanOrNull(rawRelevance.qrels_hash_match) ?? booleanOrNull(rawRelevance.hash_match),
    evaluationUnit: textOrNull(rawRelevance.evaluation_unit) || textOrNull(qrelsMetadata.evaluation_unit),
    relevantThreshold: finiteNumber(rawRelevance.relevant_threshold ?? qrelsMetadata.relevant_threshold),
    judgmentScale: isObject(rawRelevance.judgment_scale) ? rawRelevance.judgment_scale : isObject(qrelsMetadata.judgment_scale) ? qrelsMetadata.judgment_scale : {},
    numQueries: sampleCount(rawRelevance.num_queries ?? qrelsMetadata.num_queries),
    numCorpusChunks: sampleCount(rawRelevance.num_corpus_chunks ?? qrelsMetadata.num_corpus_chunks),
    sourceArtifacts: isObject(rawRelevance.source_artifacts) ? rawRelevance.source_artifacts : isObject(metadata.source_artifacts) ? metadata.source_artifacts : {},
    sourceHashMatches: isObject(rawRelevance.source_hash_matches) ? Object.fromEntries(Object.entries(rawRelevance.source_hash_matches).filter(([, match]) => typeof match === 'boolean')) : {},
    sourceArtifactsHashMatch: booleanOrNull(rawRelevance.source_artifacts_hash_match),
    strategySourceMapping: isObject(rawRelevance.strategy_source_mapping) ? rawRelevance.strategy_source_mapping : isObject(metadata.strategy_source_mapping) ? metadata.strategy_source_mapping : {},
    note: textOrNull(rawRelevance.note) || textOrNull(qrelsMetadata.note),
    independentHumanReview: booleanOrNull(rawRelevance.independent_human_review),
    groundTruthCodeConflicts: Array.isArray(rawRelevance.ground_truth_code_conflicts) ? rawRelevance.ground_truth_code_conflicts.filter(isObject).map(row => ({
      caseId: textOrNull(row.case_id), code: textOrNull(row.code),
      recordedLabel: textOrNull(row.recorded_label), currentLabel: textOrNull(row.current_label), status: textOrNull(row.status),
    })) : [],
  };
  const freshness = isObject(data.freshness) ? data.freshness : null;
  const warnings = new Set(Array.isArray(data.warnings) ? data.warnings.filter(x => typeof x === 'string') : []);
  warnings.add('มาตรวัดนี้ประเมินการค้นคืนเอกสาร ไม่ใช่คะแนนสุขภาพจิต ระดับความเสี่ยงทางคลินิก หรือผลการวินิจฉัย');
  if (freshness?.benchmark_current === false) warnings.add(freshness.interpretation || 'artifact ไม่ตรงกับข้อมูลรุ่นปัจจุบัน ต้องประเมินใหม่ก่อนสรุปผลรุ่นปัจจุบัน');
  if (freshness?.benchmark_current == null) warnings.add('ยังไม่มีผลตรวจสอบว่า artifact ตรงกับข้อมูลรุ่นปัจจุบัน');
  if (freshness?.taxonomy_hash_match === false) warnings.add('taxonomy ของผลประเมินไม่ตรงกับรุ่นปัจจุบัน คะแนนนี้จึงเป็นผลย้อนหลัง ต้องทบทวน ground truth และประเมินใหม่ก่อนยืนยันผลรุ่นปัจจุบัน');
  if (freshness?.ground_truth_hash_match === false) warnings.add('ground truth ของผลประเมินไม่ตรงกับชุดข้อมูลปัจจุบัน');
  if (/automated|machine/i.test(`${relevance.method || ''} ${relevance.label || ''}`)) warnings.add('relevance judgment ของชุดนี้สร้างด้วยการจับคู่คำอัตโนมัติ (automated keyword matching) ไม่ใช่คะแนนที่ผู้เชี่ยวชาญตัดสิน และไม่ยืนยันความถูกต้องทางคลินิก');
  if (relevance.hashMatch === false) warnings.add('hash ของ qrels ไม่ตรงกับบันทึกผล ต้องตรวจสอบแหล่งตัดสินความเกี่ยวข้องก่อนสรุปคะแนน');
  if (relevance.sourceArtifactsHashMatch === false) warnings.add('hash ของไฟล์อันดับค้นคืนต้นทางไม่ตรงกับบันทึกอย่างน้อยหนึ่งไฟล์ ต้องตรวจสอบก่อนสรุปผล');
  if (relevance.artifactKind === 'rescored_recorded_rankings') warnings.add('คะแนนนี้คำนวณใหม่จากอันดับค้นคืนที่บันทึกไว้ เป็นผลย้อนหลัง ไม่ใช่การรันค้นคืนใหม่ด้วยระบบรุ่นปัจจุบัน');
  if (relevance.groundTruthCodeConflicts.length) warnings.add(`ground truth มีข้อขัดแย้งของรหัสอ้างอิง ${new Set(relevance.groundTruthCodeConflicts.map(row => row.caseId).filter(Boolean)).size} เคส ต้องให้ผู้เชี่ยวชาญทบทวนก่อนประเมินด้วย taxonomy ปัจจุบัน`);

  const systemIds = [...new Set([...Object.keys(rawAggregates), ...Object.keys(perStrategy)])];
  const systems = systemIds.map(id => ({ id, name: id }));
  const candidates = new Set();
  for (const raw of Object.values(rawAggregates)) {
    if (isObject(raw)) Object.keys(raw).forEach(id => { if (metricDefinition(id)) candidates.add(id); });
  }
  for (const rows of Object.values(perStrategy)) {
    if (!Array.isArray(rows)) continue;
    for (const row of rows) {
      if (isObject(row?.metrics)) Object.keys(row.metrics).forEach(id => { if (metricDefinition(id)) candidates.add(id); });
    }
  }
  const definitions = [...candidates].map(metricDefinition);
  const aggregates = systems.flatMap(system => definitions.map(metric => {
    const raw = rawAggregates[system.id]?.[metric.id];
    const stats = isObject(raw) ? raw : {};
    return {
      systemId: system.id, metricId: metric.id,
      value: recordedMetric(isObject(raw) ? raw.mean : raw, metric, warnings),
      n: sampleCount(stats.n), std: finiteNumber(stats.std),
      min: recordedMetric(stats.min, metric, warnings), max: recordedMetric(stats.max, metric, warnings),
    };
  }));

  const caseMap = new Map();
  const denominatorSources = new Set(Array.isArray(rawRelevance.denominator_sources) ? rawRelevance.denominator_sources.filter(textOrNull) : []);
  let repeated = false;
  for (const [systemId, rows] of Object.entries(perStrategy)) {
    if (!Array.isArray(rows)) continue;
    for (const row of rows) {
      const id = textOrNull(row?.case_id);
      if (!id) {
        warnings.add('พบผลรายเคสที่ไม่มี case_id จึงไม่ใช้สร้างแถวหรือจับคู่ข้ามระบบ');
        continue;
      }
      if (!caseMap.has(id)) caseMap.set(id, { id, category: categoryLabel(row.category), complexity: textOrNull(row.complexity), observations: {}, corpusRelevantCounts: new Set() });
      const target = caseMap.get(id);
      if (!target.observations[systemId]) target.observations[systemId] = [];
      else repeated = true;
      const metrics = isObject(row.metrics) ? row.metrics : {};
      if (textOrNull(metrics.total_relevant_source)) denominatorSources.add(metrics.total_relevant_source);
      const corpusRelevantCount = metrics.total_relevant_source === 'corpus_qrels' ? sampleCount(metrics.total_relevant) : null;
      if (corpusRelevantCount !== null) target.corpusRelevantCounts.add(corpusRelevantCount);
      target.observations[systemId].push(Object.fromEntries(definitions.map(metric => [metric.id, recordedMetric(metrics[metric.id], metric, warnings)])));
    }
  }
  const cases = [...caseMap.values()].map(row => {
    const values = {};
    const counts = {};
    for (const id of systemIds) {
      values[id] = {};
      counts[id] = {};
      for (const metric of definitions) {
        const observations = (row.observations[id] || []).map(item => item[metric.id]).filter(value => value !== null);
        counts[id][metric.id] = observations.length;
        values[id][metric.id] = observations.length ? observations.reduce((sum, value) => sum + value, 0) / observations.length : null;
      }
    }
    const corpusRelevantCount = row.corpusRelevantCounts.size === 1 ? [...row.corpusRelevantCounts][0] : null;
    return { id: row.id, category: row.category, complexity: row.complexity, corpusRelevantCount, values, counts };
  });
  if (repeated) warnings.add('ผลรายเคสที่บันทึกซ้ำแสดงค่าเฉลี่ยของรายการจริงภายใน case_id และระบบเดียวกัน พร้อมจำนวนรายการที่ใช้');
  if (denominatorSources.has('retrieved_only')) warnings.add('artifact ใช้ retrieved_only: MAP, Recall, F1 และ nDCG อ้างอิงชุดผลที่ค้นคืน ไม่ยืนยันความครอบคลุมเอกสารทั้งคลัง');
  if (denominatorSources.has('corpus_qrels')) warnings.add('ตัวหาร relevance ใช้ corpus_qrels ของคลังที่บันทึกไว้ อ่านคะแนนร่วมกับวิธีสร้าง judgment และขอบเขตคลัง ไม่ใช่หลักฐานยืนยันผลการดูแลผู้รับบริการ');
  if (!denominatorSources.size) warnings.add('artifact ไม่ระบุชุดเอกสารที่ใช้เป็นตัวหาร relevance ในผลรายเคส จึงยังสรุป recall ของทั้งคลังไม่ได้');
  if (!cases.length) warnings.add('ไม่มีผลรายเคสที่จับคู่กับ artifact นี้ แสดงได้เฉพาะค่าสรุปที่บันทึก');

  // Offer only recorded measurements; metadata top_k never creates an unmeasured metric.
  const metrics = definitions.filter(metric => aggregates.some(row => row.metricId === metric.id && row.value !== null) || cases.some(row => systemIds.some(id => row.values[id][metric.id] !== null)));
  const availableIds = new Set(metrics.map(metric => metric.id));
  return {
    systems, metrics, aggregates: aggregates.filter(row => availableIds.has(row.metricId)), cases,
    source: {
      name: relevance.method === 'automated_keyword_matching' ? 'ผลค้นคืนเทียบ Corpus qrels อัตโนมัติ' : 'Recorded evaluation artifact',
      path: textOrNull(metadata.benchmark_source), casesPath: textOrNull(metadata.cases_source),
      timestamp: textOrNull(metadata.timestamp), datasetSize: sampleCount(metadata.num_cases),
      topK: sampleCount(metadata.top_k), split: textOrNull(metadata.split), problemSource: textOrNull(metadata.problem_source),
      freshness, caseLevelAvailable: cases.length > 0,
      denominatorSources: [...denominatorSources],
      taxonomyHash: textOrNull(metadata.taxonomy_sha256), groundTruthHash: textOrNull(metadata.ground_truth_sha256),
      evaluationCodeHash: textOrNull(metadata.evaluation_code_sha256),
      qrelsPath: relevance.qrelsPath,
      relevance,
      metricContract: { precisionDenominator: textOrNull(rawMetricContract.precision_denominator) },
    },
    warnings: [...warnings],
  };
}

export async function fetchVisualizationData({ signal, fetchImpl = globalThis.fetch, baseUrl, timeoutMs = 30_000 } = {}) {
  if (signal?.aborted) throw signal.reason;
  const configuredBase = import.meta.env?.VITE_API_BASE_URL?.trim();
  const base = (baseUrl ?? (configuredBase || (import.meta.env?.DEV ? '/api' : ''))).replace(/\/$/, '');
  const controller = new AbortController();
  const cancelFromCaller = () => controller.abort(signal.reason);
  signal?.addEventListener('abort', cancelFromCaller, { once: true });
  const waitMs = finiteNumber(timeoutMs) !== null && timeoutMs > 0 ? timeoutMs : 30_000;
  const timeout = setTimeout(() => controller.abort(new DOMException(`โหลดผลการประเมินใช้เวลาเกิน ${waitMs / 1000} วินาที กรุณาตรวจสอบการเชื่อมต่อ API แล้วกดลองโหลดใหม่`, 'TimeoutError')), waitMs);
  let rejectOnAbort;
  const aborted = new Promise((_, reject) => {
    rejectOnAbort = () => reject(controller.signal.reason);
    controller.signal.addEventListener('abort', rejectOnAbort, { once: true });
  });
  try {
    return await Promise.race([
      (async () => {
        const response = await fetchImpl(`${base}/evaluation/artifacts`, { signal: controller.signal, headers: { Accept: 'application/json' } });
        if (!response.ok) throw new Error(`โหลดผลการประเมินไม่สำเร็จ (HTTP ${response.status}) กรุณาตรวจสอบ API แล้วลองอีกครั้ง`);
        return normalizeEvaluationData(await response.json());
      })(),
      aborted,
    ]);
  } finally {
    clearTimeout(timeout);
    signal?.removeEventListener('abort', cancelFromCaller);
    controller.signal.removeEventListener('abort', rejectOnAbort);
  }
}

export function formatMetricValue(value, metric) {
  if (finiteNumber(value) === null) return '—';
  const definition = typeof metric === 'string' ? metricDefinition(metric) : metric;
  const formatted = new Intl.NumberFormat('en-US', { minimumFractionDigits: 4, maximumFractionDigits: 4 }).format(value);
  return definition?.unit === 'seconds' ? `${formatted} วินาที` : formatted;
}

export function getMetricReading(metricId, value) {
  if (finiteNumber(value) === null) return 'ไม่มีค่าที่บันทึกสำหรับมาตรวัดนี้';
  const metric = metricDefinition(metricId);
  if (!metric) return 'ไม่มีคำอธิบายมาตรวัดนี้';
  const lead = metricId === 'MAP' ? 'ค่าเฉลี่ย AP' : metricId === 'MRR' ? 'ค่าเฉลี่ย RR' : metric.label;
  return `${lead} = ${formatMetricValue(value, metric)} · ${metric.interpretation}`;
}
