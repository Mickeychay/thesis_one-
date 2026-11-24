import { useEffect, useMemo, useRef, useState } from 'react';
import '../styles/workspace.css';

const runtimeLabels = { ready: 'ระบบพร้อม', degraded: 'ระบบจำกัด', loading: 'กำลังเตรียมระบบ', error: 'ระบบขัดข้อง' };
const workspaceLabels = { analysis: 'CASE WORKSPACE', explainability: 'EXPLAINABILITY', evaluation: 'RESEARCH EVIDENCE', visualizations: 'SYSTEM / VISUAL ANALYTICS', 'case-visualizations': 'CASE / VISUAL ANALYTICS' };

function BrandMark({ compact = false }) {
  return <div className={`workspace-brand${compact ? ' workspace-brand-compact' : ''}`}>
    <span className="workspace-brand-symbol" aria-hidden="true"><svg viewBox="0 0 32 32" fill="none"><path d="M7 23V9m0 7h10m0 0V7m0 9v9m0-9h8" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/><circle cx="7" cy="9" r="3" fill="currentColor"/><circle cx="7" cy="23" r="3" fill="currentColor"/><circle cx="17" cy="7" r="3" fill="currentColor"/><circle cx="17" cy="25" r="3" fill="currentColor"/><circle cx="25" cy="16" r="3" fill="currentColor"/></svg></span>
    <span className="workspace-brand-name"><strong>H2L<span>Clinical</span></strong>{!compact && <small>CLINICAL RESEARCH WORKSPACE</small>}</span>
  </div>;
}

function Navigation({ activeTab, navItems, onNavigate }) {
  const groups = useMemo(() => {
    const output = [];
    navItems.forEach((item, index) => {
      let group = output.find((entry) => entry.id === item.group);
      if (!group) { group = { id: item.group, label: item.groupLabel, items: [] }; output.push(group); }
      group.items.push({ ...item, index });
    });
    return output;
  }, [navItems]);
  return <nav aria-label="เมนูหลัก" className="workspace-navigation">{groups.map((group) => <div className="workspace-nav-group" key={group.id}>
    <p className="workspace-nav-group-label">{group.label}</p>
    {group.items.map((item) => <button key={item.id} type="button" className={`workspace-nav-item${activeTab === item.id ? ' is-active' : ''}`} aria-current={activeTab === item.id ? 'page' : undefined} onClick={() => onNavigate(item.id)}>
      <span className="material-symbols-outlined workspace-nav-icon" aria-hidden="true">{item.icon}</span>
      <span className="workspace-nav-copy"><strong>{item.label}</strong><small>{item.description}</small></span>
      <span className="workspace-nav-index" aria-hidden="true">{String(item.index + 1).padStart(2, '0')}</span>
    </button>)}
  </div>)}</nav>;
}

export default function ClinicalShell({ activeTab, caseStatusLabel, caseStatusTone = 'neutral', children, headerExtras, navItems, onNavigate, onToggleTheme, onVerifyRuntime, runtimeStatus, theme }) {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const menuButton = useRef(null);
  const drawer = useRef(null);
  const closeButton = useRef(null);
  const activeItem = navItems.find((item) => item.id === activeTab) || navItems[0];
  const runtime = runtimeStatus?.status in runtimeLabels ? runtimeStatus.status : 'error';
  const closeDrawer = () => { setMobileNavOpen(false); window.requestAnimationFrame(() => menuButton.current?.focus()); };
  const handleNavigate = (id) => { setMobileNavOpen(false); onNavigate(id); window.requestAnimationFrame(() => document.getElementById('main-content')?.focus()); };
  useEffect(() => {
    if (!mobileNavOpen) return undefined;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    closeButton.current?.focus();
    const onKey = (event) => {
      if (event.key === 'Escape') { setMobileNavOpen(false); window.requestAnimationFrame(() => menuButton.current?.focus()); return; }
      if (event.key !== 'Tab') return;
      const items = [...(drawer.current?.querySelectorAll('button:not([disabled]), a[href], [tabindex="0"]') || [])];
      const first = items[0]; const last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
    };
    document.addEventListener('keydown', onKey);
    return () => { document.body.style.overflow = overflow; document.removeEventListener('keydown', onKey); };
  }, [mobileNavOpen]);
  return <div className="h2l-shell" data-workspace={activeTab}>
    <a className="workspace-skip" href="#main-content" onClick={(event) => { event.preventDefault(); document.getElementById('main-content')?.focus(); }}>ข้ามไปยังเนื้อหาหลัก</a>
    <aside className="workspace-sidebar workspace-desktop-sidebar" inert={mobileNavOpen ? true : undefined}>
      <BrandMark />
      <div className="workspace-sidebar-caption"><span />พื้นที่ทำงานวิจัยและทบทวนเคส</div>
      <Navigation activeTab={activeTab} navItems={navItems} onNavigate={handleNavigate} />
      <div className="workspace-sidebar-bottom">
        <div className="workspace-sidebar-note"><span className="material-symbols-outlined" aria-hidden="true">verified_user</span><p>ข้อมูลช่วยตัดสินใจ<strong>ทบทวนด้วยวิจารณญาณวิชาชีพ</strong></p></div>
        <button className="workspace-system-button" onClick={onVerifyRuntime} type="button"><span className="material-symbols-outlined" aria-hidden="true">monitor_heart</span>ตรวจสอบระบบ<span className={`workspace-status-dot ${runtime}`} /></button>
        <p className="workspace-sidebar-footnote">H2L · Human-in-the-loop research</p>
      </div>
    </aside>
    <header className="workspace-topbar" inert={mobileNavOpen ? true : undefined}>
      <div className="workspace-topbar-leading">
        <button className="workspace-icon-button workspace-menu-toggle" aria-label="เปิดเมนูหลัก" aria-expanded={mobileNavOpen} aria-controls="workspace-mobile-menu" ref={menuButton} onClick={() => setMobileNavOpen(true)} type="button"><span className="material-symbols-outlined" aria-hidden="true">menu</span></button>
        <div className="workspace-mobile-brand"><BrandMark compact /></div>
        <div className="workspace-breadcrumb"><span>พื้นที่ทำงาน</span><span className="material-symbols-outlined" aria-hidden="true">chevron_right</span><strong>{activeItem.label}</strong><small>{workspaceLabels[activeTab]}</small></div>
      </div>
      <div className="workspace-topbar-actions">
        <button className={`workspace-runtime ${runtime}`} aria-label={`สถานะระบบ: ${runtimeLabels[runtime]}. กดเพื่อตรวจสอบอีกครั้ง`} onClick={onVerifyRuntime} type="button"><span className={`workspace-status-dot ${runtime}`} /><span>{runtimeLabels[runtime]}</span></button>
        <button className="workspace-icon-button" aria-label={theme === 'dark' ? 'เปลี่ยนเป็นโหมดสว่าง' : 'เปลี่ยนเป็นโหมดมืด'} onClick={onToggleTheme} type="button"><span className="material-symbols-outlined" aria-hidden="true">{theme === 'dark' ? 'light_mode' : 'dark_mode'}</span></button>
        <span className={`workspace-case-status ${caseStatusTone}`}>{caseStatusLabel}</span>
        {headerExtras}
      </div>
    </header>
    {mobileNavOpen && <div className="workspace-mobile-dialog" role="dialog" aria-modal="true" aria-label="เมนูหลัก" id="workspace-mobile-menu">
      <button className="workspace-drawer-backdrop" type="button" aria-label="ปิดเมนูหลัก" tabIndex={-1} onClick={closeDrawer} />
      <aside className="workspace-sidebar workspace-drawer" ref={drawer}>
        <div className="workspace-drawer-heading"><BrandMark compact /><button className="workspace-icon-button" aria-label="ปิดเมนู" type="button" onClick={closeDrawer} ref={closeButton}><span className="material-symbols-outlined" aria-hidden="true">close</span></button></div>
        <div className="workspace-sidebar-caption"><span />พื้นที่ทำงานวิจัยและทบทวนเคส</div>
        <Navigation activeTab={activeTab} navItems={navItems} onNavigate={handleNavigate} />
        <button className="workspace-system-button" onClick={onVerifyRuntime} type="button"><span className="material-symbols-outlined" aria-hidden="true">monitor_heart</span>ตรวจสอบระบบ</button>
      </aside>
    </div>}
    <main className="workspace-main" id="main-content" tabIndex={-1} inert={mobileNavOpen ? true : undefined}><div className="workspace-content">{children}</div><footer className="workspace-footer"><span>H2L Clinical Social Work</span><span>ผลการวิเคราะห์ต้องผ่านการทบทวนโดยผู้ปฏิบัติงาน</span></footer></main>
  </div>;
}
