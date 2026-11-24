import { useMemo, useRef, useState } from 'react';
import { buildResearchEvidence } from '../services/researchEvidence.js';
import './ResearchEvidence.css';

const firstTopic = 'inference';
const topicIcons = {
  inference: 'analytics',
  ablation: 'experiment',
  relevance: 'fact_check',
  polarity: 'format_quote',
  design: 'science',
  readiness: 'verified',
};
const topicOrder = Object.keys(topicIcons);
const statuses = {
  current: 'ตรงกับรุ่นปัจจุบัน',
  historical: 'ผลตามรุ่นที่บันทึก',
  missing: 'ยังไม่มีหลักฐาน',
};
const dateFormat = new Intl.DateTimeFormat('th-TH', { dateStyle: 'medium', timeStyle: 'short' });

function Icon({ name }) {
  return <span aria-hidden="true" className="material-symbols-outlined">{name}</span>;
}

function RecordedDate({ value }) {
  const date = new Date(value);
  if (!value) return null;
  if (Number.isNaN(date.getTime())) return <span>{value}</span>;
  return <time dateTime={date.toISOString()}>{dateFormat.format(date)}</time>;
}

function SourceStatus({ status }) {
  return <span className="research-source-status" data-status={status}>
    <span aria-hidden="true" />{statuses[status]}
  </span>;
}

function EvidenceTable({ topic }) {
  const wide = topic.columns.length > 4;

  return (
    <>
      {wide && <p className="research-table-hint"><Icon name="swap_horiz" />เลื่อนตารางเพื่อดูค่าทั้งหมด</p>}
      <div className="research-table-scroll" role="region" aria-label={`ตารางผล · ${topic.label}`} tabIndex={0}>
        <table className="research-table" data-wide={wide}>
          <thead><tr>{topic.columns.map(column => <th key={column.key} scope="col">{column.label}</th>)}</tr></thead>
          <tbody>{topic.rows.map(row => (
            <tr key={row.id}>
              {topic.columns.map(({ key }, index) => index === 0
                ? <th key={key} scope="row">{row[key] ?? '—'}</th>
                : <td key={key} data-field={key}>{row[key] ?? '—'}</td>)}
            </tr>
          ))}</tbody>
        </table>
      </div>
    </>
  );
}

function EvidenceArticle({ topic, sources, onSource }) {
  return (
    <article className="research-article" id="research-panel" aria-labelledby="research-topic-title">
      <header className="research-article-intro">
        <SourceStatus status={topic.status} />
        <h2 id="research-topic-title">{topic.title}</h2>
        <p>{topic.finding || topic.description}</p>
      </header>

      {topic.status === 'missing' ? (
        <p className="research-topic-empty">ยังไม่มีไฟล์ผลทดลองสำหรับหัวข้อนี้</p>
      ) : (
        <>
          {topic.facts.length > 0 && (
            <dl className="research-facts">
              {topic.facts.map(({ label, value }) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}
            </dl>
          )}
          {topic.rows.length > 0 && <EvidenceTable topic={topic} />}
          {topic.finding && (
            <details className="research-method">
              <summary><Icon name="science" /><span>วิธีทดลองและวิธีอ่านผล</span><Icon name="expand_more" /></summary>
              <p>{topic.description}</p>
            </details>
          )}
          {topic.note && <aside className="research-reading-note"><Icon name="info" /><p>{topic.note}</p></aside>}
        </>
      )}

      {sources.length > 0 && (
        <footer className="research-topic-sources">
          <span>แหล่งอ้างอิงของหัวข้อนี้</span>
          <div>{sources.map(source => (
            <button key={source.id} type="button" onClick={() => onSource(source.id)}>
              <Icon name="description" /><span>{source.label}</span><Icon name="arrow_downward" />
            </button>
          ))}</div>
        </footer>
      )}
    </article>
  );
}

function SourceRegistry({ sources, sourceRefs, headingRef, lastSyncedAt, refreshing, onRefresh }) {
  const [copyFeedback, setCopyFeedback] = useState(null);

  async function copyPath(source) {
    try {
      await navigator.clipboard.writeText(source.path);
      setCopyFeedback({ id: source.id, message: 'คัดลอกแล้ว' });
    } catch {
      setCopyFeedback({ id: source.id, message: 'เลือกข้อความในช่องพาธเพื่อคัดลอก' });
    }
  }

  return (
    <section className="research-registry" aria-labelledby="research-registry-title">
      <header className="research-registry-header">
        <div>
          <h2 id="research-registry-title" ref={headingRef} tabIndex={-1}>ทะเบียนแหล่งข้อมูล</h2>
          <p>พาธและวันที่บันทึกที่ใช้อ้างอิงในหน้านี้</p>
        </div>
        <div className="research-registry-actions">
          {lastSyncedAt && <span>อ่านข้อมูลล่าสุด <RecordedDate value={lastSyncedAt} /></span>}
          <button type="button" className="research-utility-button" onClick={onRefresh} disabled={refreshing}>
            <Icon name="refresh" />{refreshing ? 'กำลังอ่านข้อมูล…' : 'โหลดหลักฐานใหม่'}
          </button>
        </div>
      </header>
      <div className="research-source-list">
        {sources.map(source => (
          <details className="research-source" key={source.id} ref={node => { sourceRefs.current[source.id] = node; }}>
            <summary>
              <Icon name="description" />
              <span className="research-source-name">{source.label}</span>
              <SourceStatus status={source.status} />
              <Icon name="expand_more" />
            </summary>
            <div className="research-source-body">
              <p>{source.description}</p>
              {source.timestamp && <p>วันที่บันทึก <RecordedDate value={source.timestamp} /></p>}
              {source.path && <div className="research-path">
                <code>{source.path}</code>
                <button aria-label={`คัดลอกพาธ · ${source.label}`} className="research-utility-button" onClick={() => copyPath(source)} type="button">
                  <Icon name="content_copy" /><span>คัดลอกพาธ</span>
                </button>
                {copyFeedback?.id === source.id && <span className="research-copy-feedback" role="status">{copyFeedback.message}</span>}
              </div>}
            </div>
          </details>
        ))}
      </div>
    </section>
  );
}

export default function ResearchEvidence({ evaluationSummary, loadError, lastSyncedAt, onRefresh }) {
  const evidence = useMemo(() => buildResearchEvidence(evaluationSummary), [evaluationSummary]);
  const [selectedId, setSelectedId] = useState(firstTopic);
  const [refreshing, setRefreshing] = useState(false);
  const registryHeading = useRef(null);
  const sourceRefs = useRef({});
  const topics = topicOrder.map(id => evidence.topics.find(topic => topic.id === id)).filter(Boolean);
  const selected = topics.find(topic => topic.id === selectedId) || topics[0];
  const hasEvidence = evidence.status === 'current' || evidence.status === 'historical';

  function focusAndScroll(element) {
    element?.focus({ preventScroll: true });
    element?.scrollIntoView({ block: 'start' });
  }

  function openSource(id) {
    const entry = sourceRefs.current[id];
    if (!entry) return;
    entry.open = true;
    focusAndScroll(entry.querySelector('summary'));
  }

  async function reload() {
    setRefreshing(true);
    try {
      await onRefresh();
    } finally {
      setRefreshing(false);
    }
  }

  return (
    <div className="research-evidence">
      <header className="research-masthead">
        <div className="research-masthead-content">
          <h1>หลักฐานงานวิจัยของระบบ</h1>
          <p>อ่านข้อค้นพบของ H2L ตรวจวิธีทดลอง และดูว่าแต่ละข้อสรุปอ้างอิงหลักฐานชุดใด</p>
        </div>
        <a href="#/visualizations" className="research-overview-link">
          ดูภาพรวมผลของระบบ <Icon name="arrow_outward" />
        </a>
      </header>

      {loadError && hasEvidence && <p className="research-message" role="status">
        <Icon name="info" />อ่านข้อมูลล่าสุดไม่สำเร็จ กำลังแสดงหลักฐานจากการโหลดครั้งก่อน
      </p>}

      {!hasEvidence ? (
        <section className="research-empty" aria-busy={evidence.status === 'loading' && !loadError}>
          <Icon name={loadError ? 'cloud_off' : 'library_books'} />
          <h2>{loadError ? 'โหลดหลักฐานไม่สำเร็จ' : evidence.status === 'loading' ? 'กำลังอ่านหลักฐาน' : 'ยังไม่มีผลทดลองให้เปิดอ่าน'}</h2>
          {(loadError || evidence.status !== 'loading') && (
            <button type="button" className="research-utility-button" onClick={reload} disabled={refreshing}>
              <Icon name="refresh" />{refreshing ? 'กำลังอ่านข้อมูล…' : 'โหลดหลักฐานใหม่'}
            </button>
          )}
        </section>
      ) : (
        <>
          <div className="research-reader">
            <aside className="research-rail">
              <h2 id="research-index-title">คำถามวิจัยและวิธีทดลอง</h2>
              <div className="research-topic-list" role="group" aria-labelledby="research-index-title">
                {topics.map(topic => (
                  <button
                    type="button"
                    key={topic.id}
                    aria-pressed={selected.id === topic.id}
                    aria-controls="research-panel"
                    onClick={() => setSelectedId(topic.id)}
                  >
                    <Icon name={topicIcons[topic.id]} /><span>{topic.label}</span><Icon name="chevron_right" />
                  </button>
                ))}
              </div>
              <select className="research-topic-select" aria-labelledby="research-index-title" aria-controls="research-panel" value={selected.id} onChange={event => setSelectedId(event.target.value)}>
                {topics.map(topic => <option key={topic.id} value={topic.id}>{topic.label}</option>)}
              </select>
              <button className="research-registry-link" type="button" onClick={() => focusAndScroll(registryHeading.current)}>
                <Icon name="folder_open" />ทะเบียนแหล่งข้อมูล<Icon name="arrow_downward" />
              </button>
            </aside>
            <span className="sr-only" role="status">{selected.title}</span>
            <EvidenceArticle
              key={selected.id}
              topic={selected}
              sources={selected.sourceIds.map(id => evidence.sources.find(source => source.id === id)).filter(Boolean)}
              onSource={openSource}
            />
          </div>
          <SourceRegistry sources={evidence.sources} sourceRefs={sourceRefs} headingRef={registryHeading} lastSyncedAt={lastSyncedAt} refreshing={refreshing} onRefresh={reload} />
        </>
      )}
    </div>
  );
}
