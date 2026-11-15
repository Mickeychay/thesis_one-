import { useEffect, useState } from 'react';
import { useAuth } from '../AuthContext.jsx';
import { AuthLayout } from '../components/AuthLayout.jsx';

export function SsoCallbackPage({ onNavigate, provider = 'google' }) {
  const { socialLogin } = useAuth();
  const [stage, setStage] = useState('verifying');
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        setStage('verifying');
        await new Promise((r) => setTimeout(r, 600));
        if (cancelled) return;
        setStage('exchanging');
        await new Promise((r) => setTimeout(r, 600));
        if (cancelled) return;
        await socialLogin({ provider });
        if (cancelled) return;
        setStage('done');
        window.setTimeout(() => onNavigate?.('app'), 400);
      } catch (err) {
        if (cancelled) return;
        setStage('error');
        setError(err.message || 'การเข้าสู่ระบบผ่าน SSO ล้มเหลว');
      }
    })();
    return () => { cancelled = true; };
  }, [provider, socialLogin, onNavigate]);

  const stageInfo = {
    verifying: { icon: 'science', label: 'กำลังจำลองการตรวจสอบสิทธิ์', tone: 'text-teal-700 dark:text-teal-300' },
    exchanging: { icon: 'sync', label: 'กำลังสร้างเซสชันสาธิต', tone: 'text-sky-700 dark:text-sky-300' },
    done: { icon: 'task_alt', label: 'เข้าสู่ระบบสำเร็จ', tone: 'text-emerald-700 dark:text-emerald-300' },
    error: { icon: 'error', label: 'ไม่สามารถเข้าสู่ระบบได้', tone: 'text-red-700 dark:text-red-300' },
  }[stage];

  return (
    <AuthLayout footerNote={null}>
      <div className="space-y-6 text-center">
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-[#0d2734] text-white shadow-lg">
          <span aria-hidden="true" className={`material-symbols-outlined text-[28px] ${stage === 'verifying' || stage === 'exchanging' ? 'animate-spin' : ''}`}>
            {stageInfo.icon}
          </span>
        </div>
        <div>
          <h2 className="font-headline text-2xl font-bold text-on-surface">กำลังทดลองขั้นตอน SSO</h2>
          <p className={`mt-2 text-sm ${stageInfo.tone}`}>{stageInfo.label}</p>
          <p className="mt-1 text-xs text-on-surface-variant">
            โปรไฟล์จำลอง: {provider === 'google' ? 'Google Workspace' : 'Hospital SSO'} · ไม่มีการเชื่อมต่อผู้ให้บริการจริง
          </p>
        </div>

        <ul className="space-y-2 text-left text-sm">
          <Step label="จำลองขั้นตอนตรวจสอบสิทธิ์" state={stage} target="verifying" />
          <Step label="สร้างเซสชันทดสอบในเบราว์เซอร์" state={stage} target="exchanging" />
          <Step label="เข้าสู่แดชบอร์ด" state={stage} target="done" />
        </ul>

        {stage === 'error' && (
          <div className="space-y-3">
            <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-200" role="alert">
              {error}
            </div>
            <button
              className="inline-flex items-center gap-2 rounded-lg bg-[#0d2734] px-4 py-2 text-sm font-semibold text-white hover:bg-[#16394a]"
              onClick={() => onNavigate?.('login')}
              type="button"
            >
              <span aria-hidden="true" className="material-symbols-outlined text-[18px]">arrow_back</span>
              กลับไปหน้าเข้าสู่ระบบ
            </button>
          </div>
        )}
      </div>
    </AuthLayout>
  );
}

const STAGE_ORDER = ['verifying', 'exchanging', 'done'];

function Step({ label, state, target }) {
  const currentIdx = STAGE_ORDER.indexOf(state);
  const targetIdx = STAGE_ORDER.indexOf(target);
  let icon = 'pending';
  let tone = 'text-slate-400';
  if (state === 'error' && target === 'verifying') {
    icon = 'close';
    tone = 'text-red-600';
  } else if (state === target) {
    icon = 'progress_activity';
    tone = 'text-teal-700 dark:text-teal-300';
  } else if (targetIdx < currentIdx || state === 'done') {
    icon = 'check_circle';
    tone = 'text-emerald-600 dark:text-emerald-300';
  }
  return (
    <li className="flex items-center gap-3 rounded-lg border border-slate-200 bg-white px-3 py-2.5 dark:border-slate-700 dark:bg-slate-900">
      <span aria-hidden="true" className={`material-symbols-outlined text-[20px] ${tone} ${icon === 'progress_activity' ? 'animate-spin' : ''}`}>
        {icon}
      </span>
      <span className="flex-1 text-on-surface">{label}</span>
    </li>
  );
}
