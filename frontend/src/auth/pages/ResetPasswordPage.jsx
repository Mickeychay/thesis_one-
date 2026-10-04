import { useMemo, useState } from 'react';
import { useAuth } from '../AuthContext.jsx';
import { AuthLayout } from '../components/AuthLayout.jsx';
import { FieldError, Label, PasswordInput } from '../components/FormControls.jsx';
import { scorePassword } from '../components/FormControls.jsx';

export function ResetPasswordPage({ onNavigate, email: initialEmail = '' }) {
  const { resetPassword, validators } = useAuth();
  const [email, setEmail] = useState(initialEmail);
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const strength = useMemo(() => scorePassword(password), [password]);

  const validate = () => {
    const next = {
      email: validators.email(email),
      password: validators.password(password),
      confirmPassword: validators.confirmPassword(confirmPassword, password),
    };
    if (strength < 2) next.password = next.password || 'รหัสผ่านยังไม่ปลอดภัยเพียงพอ';
    Object.keys(next).forEach((k) => { if (!next[k]) delete next[k]; });
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setFormError(null);
    if (!validate()) return;
    setBusy(true);
    try {
      await resetPassword({ email: email.trim(), newPassword: password });
      setDone(true);
    } catch (err) {
      setFormError(err.message || 'ไม่สามารถรีเซ็ตรหัสผ่านได้');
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
        <h2 className="font-headline text-2xl font-bold text-on-surface">ตั้งรหัสผ่านใหม่</h2>
        <p className="mt-1.5 text-sm text-on-surface-variant">
          กรอกรหัสผ่านใหม่ที่คาดเดายาก และห้ามเปิดเผยให้ผู้อื่นทราบ
        </p>
      </header>

      {done ? (
        <div className="space-y-4">
          <div className="flex items-start gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200" role="status">
            <span aria-hidden="true" className="material-symbols-outlined mt-0.5 text-[20px]">task_alt</span>
            <div>
              <p className="font-semibold">เปลี่ยนรหัสผ่านเรียบร้อย</p>
              <p className="mt-1 leading-relaxed">คุณสามารถเข้าสู่ระบบด้วยรหัสผ่านใหม่ได้ทันที</p>
            </div>
          </div>
          <button
            className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#0d2734] px-4 py-2.5 text-base font-semibold text-white hover:bg-[#16394a] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 focus-visible:ring-offset-2"
            onClick={() => onNavigate?.('login')}
            type="button"
          >
            <span aria-hidden="true" className="material-symbols-outlined text-[20px]">login</span>
            <span>ไปหน้าเข้าสู่ระบบ</span>
          </button>
        </div>
      ) : (
        <form noValidate className="space-y-4" onSubmit={handleSubmit}>
          <div>
            <Label htmlFor="reset-email" required>อีเมลองค์กร</Label>
            <input
              autoComplete="email"
              className="min-h-12 w-full rounded-lg border border-slate-300 bg-white px-3 text-base text-on-surface placeholder:text-slate-400 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/30 dark:border-slate-700 dark:bg-slate-950"
              id="reset-email"
              inputMode="email"
              onChange={(event) => setEmail(event.target.value)}
              placeholder="name@hospital.go.th"
              value={email}
            />
            <FieldError>{errors.email}</FieldError>
          </div>
          <div>
            <Label htmlFor="reset-password" required>รหัสผ่านใหม่</Label>
            <PasswordInput
              autoComplete="new-password"
              id="reset-password"
              invalid={Boolean(errors.password)}
              onBlur={() => setErrors((prev) => ({ ...prev, password: validators.password(password) }))}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="อย่างน้อย 8 ตัว มีตัวอักษรและตัวเลข"
              showStrength
              value={password}
            />
            <FieldError>{errors.password}</FieldError>
          </div>
          <div>
            <Label htmlFor="reset-confirm" required>ยืนยันรหัสผ่านใหม่</Label>
            <PasswordInput
              autoComplete="new-password"
              id="reset-confirm"
              invalid={Boolean(errors.confirmPassword)}
              onBlur={() => setErrors((prev) => ({ ...prev, confirmPassword: validators.confirmPassword(confirmPassword, password) }))}
              onChange={(event) => setConfirmPassword(event.target.value)}
              placeholder="กรอกรหัสผ่านอีกครั้ง"
              value={confirmPassword}
            />
            <FieldError>{errors.confirmPassword}</FieldError>
          </div>

          {formError && (
            <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-200" role="alert">
              <span aria-hidden="true" className="material-symbols-outlined mt-0.5 text-[18px]">error</span>
              <span>{formError}</span>
            </div>
          )}

          <button
            aria-busy={busy || undefined}
            className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#0d2734] px-4 py-2.5 text-base font-semibold text-white transition-all hover:bg-[#16394a] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-70"
            disabled={busy}
            type="submit"
          >
            {busy ? (
              <>
                <span aria-hidden="true" className="material-symbols-outlined text-[20px] animate-spin">progress_activity</span>
                <span>กำลังบันทึก...</span>
              </>
            ) : (
              <>
                <span aria-hidden="true" className="material-symbols-outlined text-[20px]">lock_reset</span>
                <span>บันทึกรหัสผ่านใหม่</span>
              </>
            )}
          </button>
        </form>
      )}
    </AuthLayout>
  );
}
