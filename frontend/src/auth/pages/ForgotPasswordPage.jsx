import { useState } from 'react';
import { useAuth } from '../AuthContext.jsx';
import { AuthLayout } from '../components/AuthLayout.jsx';
import { FieldError, Label, TextInput } from '../components/FormControls.jsx';

export function ForgotPasswordPage({ onNavigate }) {
  const { forgotPassword, validators } = useAuth();
  const [email, setEmail] = useState('');
  const [error, setError] = useState(null);
  const [hint, setHint] = useState(null);
  const [demoHint, setDemoHint] = useState(null);
  const [busy, setBusy] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);
    setHint(null);
    setDemoHint(null);
    const validationError = validators.email(email);
    if (validationError) {
      setError(validationError);
      return;
    }
    setBusy(true);
    try {
      const result = await forgotPassword({ email: email.trim() });
      setHint(result.hint);
      setDemoHint(result.demoHint);
      setSubmitted(true);
    } catch (err) {
      setError(err.message || 'ไม่สามารถดำเนินการได้');
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout footerNote={null}>
      <header className="mb-6">
        <button
          className="mb-4 inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 rounded dark:text-teal-300"
          onClick={() => onNavigate?.('login')}
          type="button"
        >
          <span aria-hidden="true" className="material-symbols-outlined text-[16px]">arrow_back</span>
          กลับไปหน้าเข้าสู่ระบบ
        </button>
        <h2 className="font-headline text-2xl font-bold text-on-surface">ลืมรหัสผ่าน?</h2>
        <p className="mt-1.5 text-sm text-on-surface-variant">
          กรอกอีเมลที่ใช้ลงทะเบียน ระบบจะส่งลิงก์รีเซ็ตรหัสผ่านให้คุณภายในไม่กี่นาที
        </p>
      </header>

      {!submitted ? (
        <form noValidate className="space-y-4" onSubmit={handleSubmit}>
          <div>
            <Label htmlFor="forgot-email" required>อีเมลองค์กร</Label>
            <TextInput
              autoComplete="email"
              autoFocus
              id="forgot-email"
              inputMode="email"
              invalid={Boolean(error)}
              leadingIcon="mail"
              onBlur={() => setError(validators.email(email))}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="name@hospital.go.th"
              value={email}
            />
            <FieldError>{error}</FieldError>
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
                <span>กำลังส่งลิงก์...</span>
              </>
            ) : (
              <>
                <span aria-hidden="true" className="material-symbols-outlined text-[20px]">send</span>
                <span>ส่งลิงก์รีเซ็ตรหัสผ่าน</span>
              </>
            )}
          </button>
        </form>
      ) : (
        <div className="space-y-4">
          <div className="flex items-start gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200" role="status">
            <span aria-hidden="true" className="material-symbols-outlined mt-0.5 text-[20px]">mark_email_read</span>
            <div>
              <p className="font-semibold">ส่งคำขอเรียบร้อย</p>
              <p className="mt-1 leading-relaxed">{hint}</p>
            </div>
          </div>

          {demoHint && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
              <div className="flex items-center gap-2 font-semibold">
                <span aria-hidden="true" className="material-symbols-outlined text-[18px]">science</span>
                โหมดทดสอบ
              </div>
              <p className="mt-2 leading-relaxed">{demoHint}</p>
            </div>
          )}

          <button
            className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-on-surface hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800"
            onClick={() => onNavigate?.('reset', { email })}
            type="button"
          >
            <span aria-hidden="true" className="material-symbols-outlined text-[20px]">lock_reset</span>
            <span>ตั้งรหัสผ่านใหม่ทันที (โหมดทดสอบ)</span>
          </button>

          <div className="text-center text-xs text-on-surface-variant">
            ไม่ได้รับอีเมล? ตรวจสอบโฟลเดอร์สแปมหรือ
            <button
              className="ml-1 font-semibold text-teal-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 rounded dark:text-teal-300"
              onClick={() => { setSubmitted(false); setHint(null); setDemoHint(null); }}
              type="button"
            >
              ลองอีกครั้ง
            </button>
          </div>
        </div>
      )}
    </AuthLayout>
  );
}
