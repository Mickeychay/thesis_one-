import { useEffect, useMemo, useRef, useState } from 'react';
import { useAuth } from '../AuthContext.jsx';
import { AuthLayout } from '../components/AuthLayout.jsx';
import { FieldError } from '../components/FormControls.jsx';

function formatCountdown(seconds) {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function OtpPage({ onNavigate, pendingUser, hint }) {
  const { loginWithOtp, resendOtp, validators } = useAuth();
  const [digits, setDigits] = useState(['', '', '', '', '', '']);
  const [formError, setFormError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [resendBusy, setResendBusy] = useState(false);
  const [resendHint, setResendHint] = useState(hint || null);
  const [resendAt, setResendAt] = useState(Date.now());
  const [now, setNow] = useState(Date.now());
  const inputRefs = useRef([]);

  const expiresAt = useMemo(() => resendAt + 5 * 60 * 1000, [resendAt]);
  const secondsLeft = Math.max(0, Math.floor((expiresAt - now) / 1000));

  useEffect(() => {
    inputRefs.current[0]?.focus();
  }, []);

  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);

  function handleChange(index, value) {
    const clean = String(value || '').replace(/\D/g, '').slice(0, 1);
    setDigits((prev) => {
      const next = prev.slice();
      next[index] = clean;
      return next;
    });
    if (clean && index < 5) {
      inputRefs.current[index + 1]?.focus();
    }
  }

  function handleKeyDown(index, event) {
    if (event.key === 'Backspace' && !digits[index] && index > 0) {
      inputRefs.current[index - 1]?.focus();
    } else if (event.key === 'ArrowLeft' && index > 0) {
      inputRefs.current[index - 1]?.focus();
    } else if (event.key === 'ArrowRight' && index < 5) {
      inputRefs.current[index + 1]?.focus();
    }
  }

  function handlePaste(event) {
    event.preventDefault();
    const pasted = String(event.clipboardData.getData('text') || '').replace(/\D/g, '').slice(0, 6);
    if (!pasted) return;
    setDigits((prev) => {
      const next = prev.slice();
      for (let i = 0; i < 6; i += 1) next[i] = pasted[i] || '';
      return next;
    });
    const lastFilled = Math.min(pasted.length, 6) - 1;
    inputRefs.current[Math.min(lastFilled + 1, 5)]?.focus();
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError(null);
    const code = digits.join('');
    const validationError = validators.otp(code);
    if (validationError) {
      setFormError(validationError);
      return;
    }
    setBusy(true);
    try {
      await loginWithOtp({ userId: pendingUser.id, code, rememberDevice: true });
      onNavigate?.('app');
    } catch (err) {
      setFormError(err.message || 'ไม่สามารถยืนยัน OTP ได้');
    } finally {
      setBusy(false);
    }
  }

  async function handleResend() {
    setResendBusy(true);
    setFormError(null);
    try {
      const result = await resendOtp({ userId: pendingUser.id });
      setResendHint(result.hint);
      setResendAt(Date.now());
    } catch (err) {
      setFormError(err.message || 'ไม่สามารถส่งรหัส OTP ใหม่ได้');
    } finally {
      setResendBusy(false);
    }
  }

  if (!pendingUser) {
    return (
      <AuthLayout footerNote={null}>
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
          <p className="font-semibold">ไม่พบเซสชัน OTP</p>
          <p className="mt-1">กรุณากลับไปหน้าเข้าสู่ระบบเพื่อเริ่มใหม่</p>
          <button
            className="mt-4 inline-flex items-center gap-2 rounded-lg bg-[#0d2734] px-4 py-2 text-sm font-semibold text-white"
            onClick={() => onNavigate?.('login')}
            type="button"
          >
            <span aria-hidden="true" className="material-symbols-outlined text-[18px]">arrow_back</span>
            กลับไปหน้าเข้าสู่ระบบ
          </button>
        </div>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout footerNote={null}>
      <header className="mb-6">
        <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 dark:text-teal-300">ทดลองยืนยันตัวตนสองชั้น</p>
        <h2 className="mt-1 font-headline text-2xl font-bold text-on-surface">กรอกรหัส OTP 6 หลัก</h2>
        <p className="mt-1.5 text-sm text-on-surface-variant">
          ใช้รหัสสาธิตที่แสดงด้านล่างสำหรับบัญชี <strong>{pendingUser.email}</strong> ไม่มีการส่งอีเมลจริง
        </p>
      </header>

      <div className="mb-4 flex items-center justify-between rounded-lg border border-teal-200 bg-teal-50/60 p-3 text-xs text-teal-900 dark:border-teal-900 dark:bg-teal-950/30 dark:text-teal-200">
        <div className="flex items-center gap-2">
          <span aria-hidden="true" className="material-symbols-outlined text-[18px]">timer</span>
          <span>รหัสหมดอายุใน <strong>{formatCountdown(secondsLeft)}</strong></span>
        </div>
        {secondsLeft === 0 && <span className="font-semibold text-red-700 dark:text-red-300">หมดอายุแล้ว</span>}
      </div>

      {resendHint && (
        <div className="mb-4 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
          <span aria-hidden="true" className="material-symbols-outlined mt-0.5 text-[18px]">science</span>
          <div>
            <p className="font-semibold">โหมดทดสอบ</p>
            <p className="mt-0.5">{resendHint}</p>
          </div>
        </div>
      )}

      <form noValidate onSubmit={handleSubmit} className="space-y-5">
        <div>
          <div className="mb-2 flex justify-between gap-2" onPaste={handlePaste}>
            {digits.map((digit, idx) => (
              <input
                aria-label={`หลักที่ ${idx + 1}`}
                aria-invalid={Boolean(formError) || undefined}
                autoComplete={idx === 0 ? 'one-time-code' : 'off'}
                className="h-14 min-w-0 max-w-12 flex-1 rounded-lg border border-slate-300 bg-white text-center font-headline text-2xl font-bold text-on-surface shadow-sm transition-all focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/30 dark:border-slate-700 dark:bg-slate-950"
                inputMode="numeric"
                key={`otp-${idx}`}
                maxLength={1}
                onChange={(event) => handleChange(idx, event.target.value)}
                onKeyDown={(event) => handleKeyDown(idx, event)}
                ref={(el) => { inputRefs.current[idx] = el; }}
                type="text"
                value={digit}
              />
            ))}
          </div>
          <FieldError>{formError}</FieldError>
        </div>

        <div className="flex items-center justify-between gap-3 text-sm">
          <button
            className="font-semibold text-teal-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 rounded disabled:cursor-not-allowed disabled:opacity-60 dark:text-teal-300"
            disabled={resendBusy || secondsLeft > 0}
            onClick={handleResend}
            type="button"
          >
            {resendBusy ? 'กำลังสร้างรหัสใหม่...' : 'สร้างรหัส OTP สาธิตใหม่'}
          </button>
          <button
            className="font-semibold text-slate-600 hover:text-slate-900 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 rounded dark:text-slate-300 dark:hover:text-white"
            onClick={() => onNavigate?.('login')}
            type="button"
          >
            ยกเลิก
          </button>
        </div>

        <button
          aria-busy={busy || undefined}
          className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#0d2734] px-4 py-2.5 text-base font-semibold text-white transition-all hover:bg-[#16394a] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-70"
          disabled={busy}
          type="submit"
        >
          {busy ? (
            <>
              <span aria-hidden="true" className="material-symbols-outlined text-[20px] animate-spin">progress_activity</span>
              <span>กำลังยืนยัน...</span>
            </>
          ) : (
            <>
              <span aria-hidden="true" className="material-symbols-outlined text-[20px]">verified</span>
              <span>ยืนยันและเข้าสู่ระบบ</span>
            </>
          )}
        </button>
      </form>
    </AuthLayout>
  );
}
