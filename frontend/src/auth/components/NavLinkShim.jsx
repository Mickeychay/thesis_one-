import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';

const INFORMATION = {
  '/terms': {
    title: 'ข้อตกลงสำหรับระบบสาธิต',
    paragraphs: [
      'H2L เป็นระบบต้นแบบเพื่อทบทวนเคสและหลักฐานงานวิจัย ผลวิเคราะห์เป็นข้อมูลประกอบการทบทวนโดยผู้ปฏิบัติงาน ไม่ใช่การยืนยันการวินิจฉัยหรือการตัดสินใจแทนผู้เชี่ยวชาญ',
      'ขั้นตอนสมัครสมาชิก เข้าสู่ระบบ OTP และ SSO ในรุ่นนี้เป็นการสาธิตภายในเบราว์เซอร์ ไม่มีการยืนยันตัวตนกับ Google หรือหน่วยงานภายนอก',
      'ใช้ข้อความตัวอย่างหรือข้อมูลที่ลดการระบุตัวบุคคล ตรวจสอบบริบท แหล่งอ้างอิง และสถานะ runtime ก่อนนำผลไปใช้',
    ],
  },
  '/privacy': {
    title: 'ข้อมูลความเป็นส่วนตัวของรุ่นสาธิต',
    paragraphs: [
      'บัญชีสาธิต รหัสผ่านสาธิต OTP และเซสชันเก็บอยู่ใน localStorage ของเบราว์เซอร์นี้ ไม่ใช่ระบบบัญชีผู้ใช้สำหรับงานจริง จึงควรใช้รหัสผ่านสมมติที่ไม่ซ้ำกับบริการอื่น',
      'เมื่อกดวิเคราะห์ ข้อความเคสและการตั้งค่าจะถูกส่งไปยัง API ที่กำหนดให้เว็บนี้ การจัดเตรียม audit และส่งผลทบทวนจะส่งข้อมูลไปยัง API เดียวกัน',
      'ระบบสาธิตไม่มีการส่งอีเมลกู้คืนรหัสผ่านหรือการเชื่อมต่อ SSO จริง และข้อมูลหน้านี้ไม่ใช่การรับรองการปฏิบัติตามกฎหมายของการติดตั้งระบบในหน่วยงาน',
    ],
  },
  '/help': {
    title: 'เริ่มใช้งาน H2L',
    paragraphs: [
      'กด “ดูบัญชี” ในหน้าเข้าสู่ระบบ แล้วเลือกกรอกบัญชี Demo อัตโนมัติ เพื่อทดลองด้วยบัญชีที่มีให้ในเครื่อง',
      'โหลดเคสตัวอย่างหรือป้อนข้อความที่ลดการระบุตัวบุคคล ตรวจสถานะ runtime จากนั้นกดวิเคราะห์เคสและค้นหาแนวทาง',
      'ใช้หน้าเหตุผลของระบบเพื่อตรวจข้อความที่พบและเส้นทางประมวลผล ส่วนผล benchmark ที่บันทึกไว้ดูได้ในหลักฐานงานวิจัยและ Visualize',
    ],
  },
};

function InformationDialog({ information, onClose }) {
  const dialogRef = useRef(null);
  useEffect(() => {
    const previousFocus = document.activeElement;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    dialogRef.current?.querySelector('button')?.focus();
    const handleKey = (event) => {
      if (event.key === 'Escape') onClose();
      if (event.key === 'Tab') {
        const controls = [...(dialogRef.current?.querySelectorAll('a[href],button:not(:disabled),[tabindex="0"]') || [])];
        const first = controls[0];
        const last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
      }
    };
    document.addEventListener('keydown', handleKey);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener('keydown', handleKey);
      previousFocus?.focus();
    };
  }, [onClose]);
  return createPortal(
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm" onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section aria-label={information.title} aria-modal="true" className="max-h-[85dvh] w-full max-w-xl overflow-y-auto rounded-2xl bg-white p-6 text-slate-800 shadow-2xl dark:bg-slate-900 dark:text-slate-100 sm:p-8" ref={dialogRef} role="dialog">
        <div className="flex items-start justify-between gap-4">
          <div><p className="text-xs font-semibold tracking-widest text-teal-700 dark:text-teal-300">H2L · LOCAL DEMONSTRATION</p><h2 className="mt-3 text-xl font-bold">{information.title}</h2></div>
          <button aria-label="ปิดข้อมูล" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-slate-100 hover:bg-slate-200 focus-visible:ring-2 focus-visible:ring-teal-600 dark:bg-slate-800" onClick={onClose} type="button"><span aria-hidden="true" className="material-symbols-outlined">close</span></button>
        </div>
        <div className="mt-5 space-y-4 text-sm leading-7 text-slate-600 dark:text-slate-300">{information.paragraphs.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}</div>
      </section>
    </div>, document.body,
  );
}

export function NavLink({ to, className, children, onClick, ...rest }) {
  const [open, setOpen] = useState(false);
  const information = INFORMATION[to];
  const close = () => setOpen(false);
  return <>
    <a aria-haspopup={information ? 'dialog' : undefined} className={className} href={to} onClick={(event) => {
      onClick?.(event);
      if (event.defaultPrevented) return;
      if (information) { event.preventDefault(); setOpen(true); }
    }} {...rest}>{children}</a>
    {open && information && <InformationDialog information={information} onClose={close} />}
  </>;
}
