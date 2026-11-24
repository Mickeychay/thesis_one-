import { useState } from 'react';
import { CASE_COMPLEXITY, CASE_OUTCOME_METRIC, pairedCaseOutcomes } from './caseOutcomes.js';
import { isRecorded } from './evidenceAtlasData.js';
import './CaseOutcomeExplorer.css';

const outcomes = [
  { key: 'better', label: 'ดีขึ้น', symbol: '↑' },
  { key: 'same', label: 'เท่าเดิม', symbol: '=' },
  { key: 'worse', label: 'แย่ลง', symbol: '↓' },
];

const score = value => value.toFixed(4);
const difference = value => `${value > 0 ? '+' : value < 0 ? '−' : ''}${Math.abs(value) < 0.00005 && value !== 0 ? '<0.0001' : score(Math.abs(value))}`;
const rankLabel = rank => rank === 'outside' ? 'ไม่พบใน 10 อันดับแรก' : `อันดับ ${rank}`;
const percent = new Intl.NumberFormat('th-TH', { style: 'percent', maximumFractionDigits: 1 });

// Paraphrases of the adversarial examples in the versioned test set, without source case text.
const exampleGroundTruthHash = '05d0937b2d90bc1861fda21532655fda23df22c3e66f86d0b50bf8ee5c05320e';
const exampleProfiles = {
  ADV_003: 'ถูกเลิกจ้างและขาดรายได้ โดยมีประวัติดูแลผู้ป่วยจิตเวชเป็นข้อมูลแทรก',
  ADV_006: 'ขอความช่วยเหลือหลังตกงาน โดยมีคำถามคัดกรองที่ผู้รับบริการตอบปฏิเสธ',
  ADV_007: 'ขอคำปรึกษาเรื่องผลกระทบจากโรงงาน โดยกล่าวถึงข่าวยาเสพติด',
  ADV_011: 'มีภาระดูแลผู้สูงอายุเพียงลำพัง และปฏิเสธปัญหาการดื่มสุรา',
};

function caseObservation(row) {
  if (row.zeroTie && row.corpusRelevantCount === 0) return 'ชุดอ้างอิงไม่มีเอกสารที่ได้เกรดความเกี่ยวข้องบวก';
  if (row.zeroTie && row.corpusRelevantCount > 0) return 'ชุดอ้างอิงมีเอกสารเกี่ยวข้อง ทั้งสองวิธีไม่พบใน 10 อันดับแรก';
  if (row.beforeRank !== null && row.afterRank !== null) {
    if (row.beforeRank === row.afterRank) return row.beforeRank === 'outside'
      ? 'ทั้งสองวิธีไม่พบหลักฐานที่เกี่ยวข้องใน 10 อันดับแรก'
      : `หลักฐานที่เกี่ยวข้องชิ้นแรกอยู่ที่อันดับ ${row.beforeRank} ทั้งสองวิธี`;
    return `หลักฐานที่เกี่ยวข้องชิ้นแรก: ${rankLabel(row.beforeRank)} → ${rankLabel(row.afterRank)}`;
  }
  return null;
}

function OutcomeExample({ status, row, includeProfiles }) {
  const observation = row ? caseObservation(row) : null;
  return <article className="co-example" data-outcome={status.key}>
    <h4 className="co-outcome"><span aria-hidden="true">{status.symbol}</span> {status.label}</h4>
    {row ? <>
      <p className="co-category">{row.category || 'ไม่ระบุหมวดกรณี'}</p>
      <p className="co-case-meta"><code>{row.id}</code> · {CASE_COMPLEXITY[row.complexity]}</p>
      {includeProfiles && exampleProfiles[row.id] && <p className="co-profile">{exampleProfiles[row.id]}</p>}
      <p className="co-score" aria-label={`Baseline ${score(row.before)} ไป H2L ${score(row.after)}`}><span>{score(row.before)}</span><span aria-hidden="true">→</span><span>{score(row.after)}</span></p>
      <p className="co-delta">ผลต่าง <strong>{difference(row.delta)}</strong></p>
      {observation && <p className="co-observation">{observation}</p>}
      {isRecorded(row.beforePrecision) && isRecorded(row.afterPrecision) && <p className="co-case-meta">สัดส่วนหลักฐานที่เกี่ยวข้องใน 10 อันดับแรก {percent.format(row.beforePrecision)} → {percent.format(row.afterPrecision)}</p>}
    </> : <p className="co-observation">ไม่พบเคสในกลุ่มนี้</p>}
  </article>;
}

function CaseOutcomeDetails({ pair, includeProfiles }) {
  const [outcome, setOutcome] = useState('better');
  const rows = pair.outcomes[outcome];
  const levels = Object.entries(pair.byComplexity).filter(([, group]) => group.total > 0);
  return <>
    <div className="co-section-heading"><h3>ตัวอย่างเคส · {pair.family}</h3><span>Baseline → H2L</span></div>
    <div className="co-examples">{outcomes.map(status => <OutcomeExample key={status.key} status={status} row={pair.outcomes[status.key][0]} includeProfiles={includeProfiles} />)}</div>
    <p className="co-note">ตัวอย่างดีขึ้นและแย่ลงเลือกจากผลต่างสูงสุดในแต่ละทิศทาง ตัวอย่างเท่าเดิมเลือกจากคะแนนร่วมสูงสุด</p>

    <div className="co-section-heading"><h3>ผลตามระดับความซับซ้อน</h3><span>{pair.family} · {pair.total} เคส</span></div>
    <table className="ve-table co-count-table">
      <caption className="sr-only">ผลรายระดับความซับซ้อนของ {pair.family}</caption>
      <thead><tr><th scope="col">ระดับของเคส</th><th scope="col">รวม</th>{outcomes.map(status => <th scope="col" key={status.key}>{status.label}</th>)}</tr></thead>
      <tbody>{levels.map(([level, group]) => <tr key={level}><th scope="row">{CASE_COMPLEXITY[level]}</th><td>{group.total}</td>{outcomes.map(status => <td data-outcome={status.key} key={status.key}>{group[status.key]}</td>)}</tr>)}</tbody>
    </table>

    <details className="co-all-cases">
      <summary>เปิดผลครบ {pair.total} เคส <span className="material-symbols-outlined" aria-hidden="true">expand_more</span></summary>
      <div className="co-filters" role="group" aria-label={`กรองผลรายเคส ${pair.family}`}>
        {outcomes.map(status => <button type="button" className="ve-button" key={status.key} aria-pressed={outcome === status.key} onClick={() => setOutcome(status.key)}>{status.label} · {pair.outcomes[status.key].length}</button>)}
      </div>
      {rows.length > 0 ? <div className="ve-table-wrap">
        <table className="ve-table co-case-table">
          <caption className="sr-only">{CASE_OUTCOME_METRIC} รายเคส · {pair.family}</caption>
          <thead><tr><th scope="col">เคสทดสอบ</th><th scope="col">Baseline</th><th scope="col">H2L</th><th scope="col">ผลต่าง</th></tr></thead>
          <tbody>{rows.map(row => <tr key={row.id}>
            <th scope="row"><strong>{row.category || 'ไม่ระบุหมวดกรณี'}</strong><small><code>{row.id}</code> · {CASE_COMPLEXITY[row.complexity]}</small>{row.zeroTie && <small>{caseObservation(row)}</small>}</th>
            <td>{score(row.before)}</td><td>{score(row.after)}</td><td data-outcome={outcome}>{difference(row.delta)}</td>
          </tr>)}</tbody>
        </table>
      </div> : <p className="co-note">ไม่พบเคสในกลุ่มนี้</p>}
    </details>
  </>;
}

function SameCaseAcrossTechniques({ pairs, caseId }) {
  const rows = pairs.flatMap(pair => outcomes.flatMap(status => {
    const row = pair.outcomes[status.key].find(candidate => candidate.id === caseId);
    return row ? [{ family: pair.family, row, status }] : [];
  }));
  if (rows.length !== pairs.length) return null;
  const example = rows[0].row;
  return <>
    <div className="co-section-heading"><h3>เคสเดียวกันในทั้งสี่เทคนิค</h3><span>Baseline → H2L</span></div>
    <p className="co-case-meta"><code>{caseId}</code> · {example.category} · {CASE_COMPLEXITY[example.complexity]}</p>
    <table className="ve-table co-count-table">
      <caption className="sr-only">ผล {CASE_OUTCOME_METRIC} ของ {caseId} ในทั้งสี่เทคนิค</caption>
      <thead><tr><th scope="col">เทคนิค</th><th scope="col">Baseline</th><th scope="col">H2L</th><th scope="col">ผลต่าง</th></tr></thead>
      <tbody>{rows.map(({ family, row, status }) => <tr key={family}>
        <th scope="row">{family}</th><td>{score(row.before)}</td><td>{score(row.after)}</td><td data-outcome={status.key}>{difference(row.delta)}</td>
      </tr>)}</tbody>
    </table>
  </>;
}

export default function CaseOutcomeExplorer({ data }) {
  const [family, setFamily] = useState('Hybrid');
  const pairs = pairedCaseOutcomes(data.cases);
  const selected = pairs.find(pair => pair.family === family && pair.total > 0) || pairs.find(pair => pair.total > 0);
  const automated = data.source.relevance?.method === 'automated_keyword_matching';
  const includeProfiles = data.source.groundTruthHash === exampleGroundTruthHash;

  return <section className="ve-panel co-panel" aria-labelledby="case-outcome-title">
    <h2 id="case-outcome-title">H2L ช่วยเคสแบบไหน</h2>
    <p className="ve-section-description">เทียบเคสเดียวกันด้วย {CASE_OUTCOME_METRIC} ซึ่งวัดคุณภาพการจัดอันดับหลักฐาน 10 อันดับแรก เลือกเทคนิคเพื่อดูตัวอย่างและผลตามระดับความซับซ้อน</p>
    {selected ? <>
      <table className="ve-table co-count-table co-techniques">
        <caption className="sr-only">จำนวนเคสที่ดีขึ้น เท่าเดิม และแย่ลงในแต่ละเทคนิค</caption>
        <thead><tr><th scope="col">เทคนิค</th>{outcomes.map(status => <th scope="col" key={status.key}>{status.label}</th>)}<th scope="col">0 ทั้งคู่</th></tr></thead>
        <tbody>{pairs.map(pair => <tr key={pair.family} className={selected.family === pair.family ? 've-selected-row' : undefined}>
          <th scope="row"><button type="button" aria-pressed={selected.family === pair.family} className="ve-table-action" disabled={!pair.total} onClick={() => setFamily(pair.family)}>{pair.family}</button></th>
          {outcomes.map(status => <td data-outcome={status.key} key={status.key}>{pair.total ? pair.outcomes[status.key].length : '—'}</td>)}
          <td>{pair.total ? pair.zeroTies : '—'}</td>
        </tr>)}</tbody>
      </table>
      <p className="co-note">
        {selected.family} เทียบได้ {selected.total} จาก {data.source.datasetSize ?? data.cases.length} เคส · คะแนนเท่ากันที่มากกว่า 0 มี {selected.outcomes.same.length - selected.zeroTies} เคส
        {selected.zeroTies > 0 && ` · ใน ${selected.zeroTies} เคสที่ได้ 0 ทั้งคู่ ชุดอ้างอิงไม่มีเอกสารเกรดบวก ${selected.noPositiveQrels} เคส และมีเอกสารเกรดบวกแต่ทั้งสองวิธีค้นไม่พบใน 10 อันดับแรก ${selected.missedPositiveQrels} เคส`}
        {selected.zeroTies > selected.noPositiveQrels + selected.missedPositiveQrels && ` · ไม่ทราบจำนวนเอกสารอ้างอิง ${selected.zeroTies - selected.noPositiveQrels - selected.missedPositiveQrels} เคส`}
      </p>
      <CaseOutcomeDetails key={selected.family} pair={selected} includeProfiles={includeProfiles} />
      {includeProfiles && <SameCaseAcrossTechniques pairs={pairs} caseId="NEG_MH_POS" />}
      <p className="co-note">หมวดและระดับความซับซ้อนอ้างอิงจากชุดทดสอบ{automated ? ' · ความเกี่ยวข้องตัดสินด้วยการจับคู่คำอัตโนมัติ' : ''} · จำนวนรายกลุ่มเป็นผลเชิงพรรณนาของชุดนี้</p>
    </> : <p className="co-note">ผลที่บันทึกไว้ไม่มีคะแนน {CASE_OUTCOME_METRIC} รายเคสครบทั้งสองวิธีสำหรับนำมาเทียบ</p>}
  </section>;
}
