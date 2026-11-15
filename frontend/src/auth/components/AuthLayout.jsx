import { NavLink } from './NavLinkShim.jsx';
import { AuthSidePanel } from './AuthSidePanel.jsx';

export function AuthLayout({ children, footerNote, sidePanel }) {
  return (
    <div className="min-h-dvh bg-background text-on-background dark:bg-[#0d131f]">
      <div className="grid min-h-dvh lg:grid-cols-[minmax(0,0.92fr)_minmax(0,1.08fr)]">
        {/* Brand / side panel — visible on lg+, collapsed on mobile */}
        <aside className="relative hidden overflow-hidden bg-[#0d2734] text-white lg:flex lg:flex-col">
          <div className="pointer-events-none absolute inset-0" aria-hidden="true">
            <div className="absolute -bottom-64 -left-48 h-[700px] w-[700px] rounded-full border border-teal-200/10" />
            <div className="absolute -bottom-48 -left-32 h-[560px] w-[560px] rounded-full border border-teal-200/10" />
            <div className="absolute -bottom-32 -left-16 h-[420px] w-[420px] rounded-full bg-teal-400/5" />
          </div>

          <div className="relative z-10 flex h-full flex-col px-10 py-10 xl:px-14 xl:py-12">
            <NavLink className="inline-flex items-center gap-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-400 focus-visible:ring-offset-2 focus-visible:ring-offset-[#0d2734] rounded-lg" to="/">
              <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-white/10 backdrop-blur">
                <span aria-hidden="true" className="material-symbols-outlined text-[22px] text-teal-300">health_and_safety</span>
              </span>
              <span className="flex flex-col">
                <span className="font-headline text-base font-bold leading-tight">H2L Clinical Social Work</span>
                <span className="text-xs text-teal-200/80">ระบบสนับสนุนการประเมินทางคลินิก</span>
              </span>
            </NavLink>

            <div className="my-auto py-14">
              {sidePanel || <AuthSidePanel />}
            </div>

            <div className="rounded-xl bg-white/5 p-4 text-xs leading-relaxed text-teal-100/80">
              <div className="flex items-center gap-2 font-semibold text-white">
                <span aria-hidden="true" className="material-symbols-outlined text-[18px] text-teal-300">shield_person</span>
                นโยบายการใช้งาน
              </div>
              <p className="mt-2">
                ระบบนี้เป็นเครื่องมือสนับสนุนการตัดสินใจ (decision support) ไม่ใช่คำวินิจฉัยสุดท้าย
                ผู้ปฏิบัติงานต้องทบทวนหลักฐานและใช้วิจารณญาณทางวิชาชีพก่อนสรุปทุกครั้ง
              </p>
            </div>
          </div>
        </aside>

        {/* Form area */}
        <main className="relative flex min-w-0 flex-col">
          <div className="flex items-center justify-between px-6 py-5 sm:px-10">
            <NavLink className="inline-flex items-center gap-2 lg:hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 rounded-lg" to="/">
              <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#0d2734] text-white">
                <span aria-hidden="true" className="material-symbols-outlined text-[22px]">health_and_safety</span>
              </span>
              <span className="font-headline text-base font-bold text-slate-950 dark:text-white">H2L Clinical</span>
            </NavLink>
            <div className="ml-auto text-xs text-on-surface-variant">
              <NavLink className="inline-flex min-h-11 items-center gap-2 font-semibold text-teal-700 hover:underline dark:text-teal-300" to="/help"><span aria-hidden="true" className="material-symbols-outlined text-[18px]">help</span>คู่มือเริ่มใช้งาน</NavLink>
            </div>
          </div>

          <div className="flex flex-1 items-start justify-center px-6 pb-10 sm:px-10">
            <div className="min-w-0 w-full max-w-md py-6 page-enter">
              <div className="mb-7 flex items-start gap-3 rounded-xl bg-slate-100 p-4 text-xs leading-relaxed text-slate-600 dark:bg-slate-800 dark:text-slate-300" role="note">
                <span aria-hidden="true" className="material-symbols-outlined mt-0.5 text-[20px] text-teal-700 dark:text-teal-300">science</span>
                <div><p className="font-semibold text-slate-900 dark:text-slate-100">Research workspace · บัญชีสาธิตในเบราว์เซอร์</p><p className="mt-1">การวิเคราะห์เรียก API ที่ตั้งค่าไว้ ส่วนบัญชี OTP และ SSO เป็นขั้นตอนจำลอง กรุณาใช้ข้อมูลและรหัสผ่านสมมติ</p></div>
              </div>
              {children}
            </div>
          </div>

          {footerNote && (
            <div className="border-t border-slate-200 px-6 py-4 text-center text-xs text-on-surface-variant dark:border-slate-800 sm:px-10">
              {footerNote}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
