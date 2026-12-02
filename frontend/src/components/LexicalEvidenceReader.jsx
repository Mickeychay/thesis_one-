import './LexicalEvidenceReader.css';

const labels = {
  agent: 'ผู้กระทำ',
  target: 'ผู้รับผล',
  participant: 'คู่กรณีร่วม',
  action: 'การกระทำ',
  negation: 'คำปฏิเสธ',
  keyword: 'คำสำคัญ',
  mention: 'บุคคล · ยังไม่ยืนยันบทบาท',
};

export default function LexicalEvidenceReader({ caseId, parts, tokens, activeToken, context, profile, events, onToken, onEvent, keywords }) {
  const isMutual = context.voice === 'mutual';
  const roles = isMutual
    ? [
        { type: 'participant', label: 'คู่กรณีที่เกี่ยวข้อง · Mutual', values: context.participants || [] },
        { type: 'action', label: 'การกระทำ · Action', values: context.actions },
      ]
    : [
        { type: 'agent', label: 'ผู้กระทำ · Agent', values: context.agents },
        { type: 'action', label: 'การกระทำ · Action', values: context.actions },
        { type: 'target', label: 'ผู้รับผล · Target', values: context.targets },
      ];
  const selectedRole = activeToken?.type;
  const related = activeToken?.relatedProblems || [];
  const activeTypeLabel = activeToken
    ? (activeToken.label && activeToken.type === 'mention' ? activeToken.label : labels[selectedRole])
    : context.voice === 'passive'
      ? 'โครงสร้างถูกกระทำ'
      : context.voice === 'active'
        ? 'โครงสร้างผู้กระทำ'
        : isMutual
          ? 'ความขัดแย้งร่วมกัน'
          : 'บริบทเหตุการณ์';
  return <section className="lex-reader" aria-labelledby="lex-title">
    <header className="lex-heading"><div><span className="lex-eyebrow">CASE LANGUAGE / {caseId || 'CURRENT SESSION'}</span><h2 id="lex-title">จากข้อความ สู่เหตุผลของระบบ</h2><p>ชี้คำเพื่อสำรวจ · กดคำหรือเลือกเหตุการณ์เพื่ออ่านรายละเอียดที่เชื่อมกัน</p></div><span className="lex-case-badge">Lexical Breakdown</span></header>
    <div className="lex-layout">
      <div className="lex-source">
        <div className="lex-section-label"><span>ข้อความที่วิเคราะห์</span><small>ANALYZED CASE TEXT</small></div>
        <div className="lex-legend">{Object.entries(labels).map(([type, label]) => <span key={type}><i data-kind={type} />{label}</span>)}</div>
        <div className="lex-prose" aria-label="ข้อความเคสพร้อมหลักฐานภาษา">{parts.map((token, index) => token.type === 'plain'
          ? <span key={`plain-${index}`}>{token.value}</span>
          : <button type="button" key={token.tokenKey} data-kind={token.type} aria-label={`${token.value} · ${token.label || labels[token.type]}`} aria-pressed={Boolean(activeToken && token.start < activeToken.end && token.end > activeToken.start)} aria-controls="lex-inspector" onPointerEnter={() => onToken(token)} onFocus={() => onToken(token)} onClick={() => onToken(token)}>{token.value}</button>)}</div>
        <div className="lex-events"><div className="lex-section-label"><span>เหตุการณ์ที่ผูกบทบาทได้</span><small>{events.length} เหตุการณ์</small></div>{events.length ? events.map((event, index) => {
          const eventSummary = event.pattern === 'mutual'
            ? `${(event.participants || []).join(' ↔ ') || 'คู่กรณีร่วม'} · ${event.actions?.join(', ') || 'ไม่ระบุการกระทำ'}`
            : `${event.agents?.join(', ') || 'ไม่ระบุผู้กระทำ'} → ${event.actions?.join(', ') || 'ไม่ระบุการกระทำ'} → ${event.targets?.join(', ') || 'ไม่ระบุผู้รับผล'}`;
          return <button type="button" key={event.event_id || index} aria-pressed={context.event?.event_id === event.event_id} onClick={() => onEvent(index)}><span className="lex-event-number">{String(index + 1).padStart(2, '0')}</span><span><strong>{eventSummary}</strong><small>{event.evidence_span}</small></span><span className="material-symbols-outlined" aria-hidden="true">arrow_outward</span></button>;
        }) : <p>ยังไม่มีเหตุการณ์ที่เชื่อมบุคคลกับการกระทำได้จากข้อความนี้</p>}</div>
        {keywords.length > 0 && <div className="lex-keywords"><span className="lex-eyebrow">คำสำคัญทั้งหมด</span><div>{keywords.map((keyword) => { const token = tokens.find((entry) => entry.type === 'keyword' && entry.value === keyword); return token ? <button type="button" key={keyword} aria-pressed={activeToken?.tokenKey === token.tokenKey} onClick={() => onToken(token)}>{keyword}</button> : <span key={keyword}>{keyword}</span>; })}</div></div>}
      </div>
      <aside className="lex-inspector" id="lex-inspector" aria-label="เหตุผลที่เชื่อมกับข้อความที่เลือก">
        <span className="lex-eyebrow">{activeToken ? 'คำที่กำลังสำรวจ' : 'เหตุการณ์ที่เลือก'}</span><h3>{activeToken ? `“${activeToken.value}”` : `เหตุการณ์ ${context.event?.event_id || '—'}`}</h3>
        <span className="lex-type" data-kind={selectedRole || (isMutual ? 'participant' : 'mention')}>{activeTypeLabel}</span>
        <p>{activeToken?.detail || context.event?.note || 'เลือกคำที่ไฮไลต์เพื่ออ่านหลักฐานและเหตุผล'}</p>
        {activeToken?.contextNote && <p className="lex-unresolved">{activeToken.contextNote}</p>}
        <div className="lex-relationship" aria-label="บทบาทในบริบทที่เลือก">{roles.map((role) => <div key={role.type} data-kind={role.type} data-active={selectedRole === role.type}><span>{role.label}</span><strong>{role.values.join(', ') || 'ยังไม่ระบุ'}</strong></div>)}</div>
        {context.status === 'unresolved' ? <p className="lex-unresolved">{selectedRole === 'mention' ? (activeToken?.detail || 'พบบุคคลในข้อความ แต่ข้อมูลยังไม่พอยืนยันบทบาทผู้กระทำหรือผู้รับผลในเหตุการณ์') : 'คำนี้ยังไม่เชื่อมกับเหตุการณ์ที่ยืนยันบทบาทได้ จึงยังไม่ระบุผู้กระทำหรือผู้รับผล'}</p> : <blockquote>{context.event.evidence_span}<small>{context.status === 'context' ? 'บริบทแวดล้อม · ไม่กำหนดบทบาทบุคคล' : isMutual ? 'ความขัดแย้งร่วมกันทั้งสองฝ่าย (mutual)' : context.voice === 'passive' ? 'เหตุการณ์นี้มีโครงสร้างถูกกระทำ' : 'บทบาทจากเหตุการณ์นี้เท่านั้น'}{context.event.needs_review ? ' · ควรทบทวน' : ''}</small></blockquote>}
        <div className="lex-linked"><div className="lex-section-label"><span>ประเด็นที่ใช้หลักฐานนี้</span><small>{related.length} รายการ</small></div>{related.length ? related.map((item, index) => <details key={`${item.code}-${index}`}><summary><strong>{item.code}</strong><span>{item.name}</span><small data-filtered={item.decision === 'filtered'}>{item.decision === 'filtered' ? 'คัดออก' : 'รับไว้'}</small></summary><p>{item.reasoning || 'ไม่มีคำอธิบายเพิ่มเติมในผลตอบกลับ'}</p></details>) : <p>ไม่มีรหัสปัญหาที่ผูกกับส่วนที่เลือกโดยตรง</p>}</div>
        {!!activeToken?.relatedPolarity?.length && <details className="lex-polarity"><summary>ผลคำปฏิเสธ · {activeToken.relatedPolarity.length} รายการ</summary>{activeToken.relatedPolarity.map((row, index) => <p key={`${row.code}-${index}`}><strong>{row.code}</strong> · {row.explanation || 'ไม่มีคำอธิบายบันทึกไว้'}</p>)}</details>}
      </aside>
    </div>
    <details className="lex-profile"><summary>สัญญาณทั้งข้อความ <span>{profile.length ?? '—'} ตัวอักษร · {(profile.negation_markers || []).length} คำปฏิเสธ · {events.length} เหตุการณ์</span></summary><p>คำปฏิเสธ: {(profile.negation_markers || []).join(', ') || 'ไม่พบ'} · บุคคลที่กล่าวถึง {(profile.actor_roles?.mentions || []).length} ตำแหน่ง (จำนวนการกล่าวถึงบุคคลไม่ใช่จำนวนบทบาทที่ยืนยันแล้ว)</p></details>
  </section>;
}
