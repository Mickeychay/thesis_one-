import { NavLink } from './NavLinkShim.jsx';

export function AuthLayout({ children, footerNote, sidePanel }) {
  return (
    <div className="min-h-dvh bg-background text-on-background dark:bg-[#0d131f]">
      <div className="grid min-h-dvh lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)]">
        {/* Brand / side panel — visible on lg+, collapsed on mobile */}
        <aside className="relative hidden overflow-hidden bg-[#0d2734] text-white lg:flex lg:flex-col">
          <div className="pointer-events-none absolute inset-0" aria-hidden="true">
            <div className="absolute inset-0 opacity-30" style={{
              backgroundImage: 'linear-gradient(rgba(45, 212, 191, 0.18) 1px, transparent 1px), linear-gradient(90deg, rgba(45, 212, 191, 0.18) 1px, transparent 1px)',
              backgroundSize: '34px 34px',
            }} />
            <div className="absolute -right-32 top-12 h-96 w-96 rounded-full bg-teal-500/20 blur-3xl" />
            <div className="absolute -bottom-24 -left-16 h-72 w-72 rounded-full bg-sky-500/15 blur-3xl" />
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

            <div className="mt-12 flex-1">
              {sidePanel}
            </div>

            <div className="mt-10 rounded-xl border border-white/10 bg-white/5 p-4 text-xs leading-relaxed text-teal-100/80 backdrop-blur">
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
        <main className="relative flex flex-col">
          <div className="flex items-center justify-between px-6 py-5 sm:px-10">
            <NavLink className="inline-flex items-center gap-2 lg:hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 rounded-lg" to="/">
              <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#0d2734] text-white">
                <span aria-hidden="true" className="material-symbols-outlined text-[22px]">health_and_safety</span>
              </span>
              <span className="font-headline text-base font-bold text-slate-950 dark:text-white">H2L Clinical</span>
            </NavLink>
            <div className="ml-auto text-xs text-on-surface-variant">
              ต้องการความช่วยเหลือ? <a className="font-semibold text-teal-700 hover:underline dark:text-teal-300" href="mailto:support@h2l.clinic">support@h2l.clinic</a>
            </div>
          </div>

          <div className="flex flex-1 items-start justify-center px-6 pb-10 sm:px-10">
            <div className="w-full max-w-md py-6 page-enter">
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
