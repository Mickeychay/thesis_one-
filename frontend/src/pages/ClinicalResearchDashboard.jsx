import { useEffect, useRef, useState } from 'react';
import { embeddedDashboardHeight } from '../utils/embeddedDashboardHeight.js';

const DASHBOARD_PATH = `${import.meta.env.BASE_URL}clinical-dashboard.html`;

export default function ClinicalResearchDashboard() {
  const frame = useRef(null);
  const [height, setHeight] = useState(3000);
  const [status, setStatus] = useState('loading');
  useEffect(() => {
    const receive = (event) => {
      if (event.origin !== window.location.origin || event.source !== frame.current?.contentWindow) return;
      if (event.data?.type !== 'h2l-clinical-height' || !Number.isFinite(event.data.height)) return;
      setHeight(embeddedDashboardHeight(frame.current, event.data.height));
      setStatus('ready');
    };
    window.addEventListener('message', receive);
    const timeout = window.setTimeout(() => setStatus((value) => value === 'loading' ? 'error' : value), 15000);
    return () => {
      window.removeEventListener('message', receive);
      window.clearTimeout(timeout);
    };
  }, []);
  return <section className="ve-research" aria-label="Overall Baseline vs H2L Retrieval Benchmark">
    <div className="ve-research-links"><span>ผลทดสอบ 4 คู่ Baseline/H2L ที่บันทึกไว้ · ใช้ชุดคำตอบอ้างอิงความเกี่ยวข้องอัตโนมัติชุดเดียวกัน</span><a href={DASHBOARD_PATH} target="_blank" rel="noreferrer">เปิดเต็มหน้า ↗</a><a href={DASHBOARD_PATH} download="H2L-clinical-dashboard.html">ดาวน์โหลด HTML</a></div>
    {status === 'loading' && <p className="ve-notice" role="status">กำลังเปิดแดชบอร์ดและอ่านข้อมูลที่ตรวจสอบแล้ว…</p>}
    {status === 'error' && <p className="ve-notice" role="alert">ยังเปิดแดชบอร์ดในหน้านี้ไม่ได้ <a href={DASHBOARD_PATH} target="_blank" rel="noreferrer">เปิด HTML เต็มหน้า</a> หรือลองโหลดใหม่ หากไม่พบไฟล์ ให้รัน npm run build ใน frontend เพื่อสร้างไฟล์แสดงผล</p>}
    <iframe ref={frame} src={DASHBOARD_PATH} title="Baseline vs H2L: Four Paired Retrieval Benchmarks" style={{ height }} allow="fullscreen" onError={() => setStatus('error')} />
  </section>;
}
