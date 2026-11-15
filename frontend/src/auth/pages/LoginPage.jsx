import { useState } from 'react';
import { useAuth } from '../AuthContext.jsx';
import { AuthLayout } from '../components/AuthLayout.jsx';
import { AuthSidePanel } from '../components/AuthSidePanel.jsx';
import { OAuthButtons, DividerWithLabel } from '../components/OAuthButtons.jsx';
import { FieldError, Label, PasswordInput, TextInput } from '../components/FormControls.jsx';
import { NavLink } from '../components/NavLinkShim.jsx';

export function LoginPage({ onNavigate }) {
  const { login, socialLogin, validators } = useAuth();
  const [email, setEmail] = useState('demo@h2l.clinic');
  const [password, setPassword] = useState('');
  const [rememberDevice, setRememberDevice] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [showDemoCredentials, setShowDemoCredentials] = useState(false);
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [busyProvider, setBusyProvider] = useState(null);

  const validate = () => {
    const next = {};
    next.email = validators.email(email);
    next.password = validators.password(password);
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
      const result = await login({ email: email.trim(), password, rememberDevice });
      if (result?.status === '2fa_required') {
        onNavigate?.('otp', { pendingUser: result.pendingUser, hint: result.hint });
        return;
      }
      onNavigate?.('app');
    } catch (err) {
      setFormError(err.message || 'ไม่สามารถเข้าสู่ระบบได้');
    } finally {
      setBusy(false);
    }
  };

  const handleSocial = async (provider) => {
    setBusyProvider(provider);
    setFormError(null);
    try {
      await socialLogin({ provider });
      onNavigate?.('app');
    } catch (err) {
      setFormError(err.message || 'การเข้าสู่ระบบด้วย SSO ล้มเหลว');
    } finally {
      setBusyProvider(null);
    }
  };

  const handleDemoFill = () => {
    setEmail('demo@h2l.clinic');
    setPassword('Demo1234!');
    setErrors({});
    setFormError(null);
    setShowDemoCredentials(false);
  };

  return (
    <AuthLayout
      sidePanel={<AuthSidePanel />}
      footerNote={(
        <span>© {new Date().getFullYear()} H2L Clinical Social Work · สงวนลิขสิทธิ์ตามกฎหมาย</span>
      )}
    >
      <header className="mb-6">
        <h2 className="font-headline text-2xl font-bold text-on-surface">เข้าสู่ระบบ</h2>
        <p className="mt-1.5 text-sm text-on-surface-variant">
          ยินดีต้อนรับกลับมา กรอกข้อมูลของคุณเพื่อเข้าถึงแดชบอร์ดการประเมิน
        </p>
      </header>

      <form noValidate onSubmit={handleSubmit} className="space-y-4">
        <div>
          <Label htmlFor="login-email" required>อีเมลองค์กร</Label>
          <TextInput
            autoComplete="email"
            autoFocus
            id="login-email"
            inputMode="email"
            invalid={Boolean(errors.email)}
            leadingIcon="mail"
            onBlur={() => setErrors((prev) => ({ ...prev, email: validators.email(email) }))}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="name@hospital.go.th"
            value={email}
          />
          <FieldError id="login-email-error">{errors.email}</FieldError>
        </div>

        <div>
          <div className="mb-1.5 flex items-baseline justify-between gap-3">
            <Label htmlFor="login-password" required>รหัสผ่าน</Label>
            <button
              className="text-xs font-semibold text-teal-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 rounded dark:text-teal-300"
              onClick={() => onNavigate?.('forgot')}
              type="button"
            >
              ลืมรหัสผ่าน?
            </button>
          </div>
          <div className="relative">
            <PasswordInput
              autoComplete="current-password"
              id="login-password"
              invalid={Boolean(errors.password)}
              onBlur={() => setErrors((prev) => ({ ...prev, password: validators.password(password) }))}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="กรอกรหัสผ่าน"
              type={showPassword ? 'text' : 'password'}
              value={password}
            />
            <button
              aria-label={showPassword ? 'ซ่อนรหัสผ่าน' : 'แสดงรหัสผ่าน'}
              className="absolute right-3 top-1/2 -translate-y-1/2 flex h-9 w-9 items-center justify-center rounded-md text-slate-500 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-slate-400 dark:hover:bg-slate-800"
              onClick={() => setShowPassword((v) => !v)}
              type="button"
            >
              <span aria-hidden="true" className="material-symbols-outlined text-[19px]">
                {showPassword ? 'visibility_off' : 'visibility'}
              </span>
            </button>
          </div>
          <FieldError id="login-password-error">{errors.password}</FieldError>
        </div>

        <label className="flex min-h-11 cursor-pointer items-center gap-3 rounded-lg border border-transparent px-1 text-sm text-on-surface hover:border-slate-200 dark:hover:border-slate-800">
          <span className="relative inline-flex shrink-0">
            <input
              checked={rememberDevice}
              className="peer sr-only"
              onChange={(event) => setRememberDevice(event.target.checked)}
              type="checkbox"
            />
            <span className="h-5 w-5 rounded border border-slate-300 bg-white transition-colors peer-checked:border-teal-600 peer-checked:bg-teal-600 peer-focus-visible:ring-2 peer-focus-visible:ring-teal-600 peer-focus-visible:ring-offset-2 dark:border-slate-600 dark:bg-slate-900" />
            <span aria-hidden="true" className="pointer-events-none absolute inset-0 flex items-center justify-center text-white opacity-0 transition-opacity peer-checked:opacity-100">
              <span className="material-symbols-outlined text-[16px]">check</span>
            </span>
          </span>
          <span className="select-none">จดจำอุปกรณ์นี้ไว้ 30 วัน</span>
        </label>

        {formError && (
          <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-200" role="alert">
            <span aria-hidden="true" className="material-symbols-outlined mt-0.5 text-[18px]">error</span>
            <span>{formError}</span>
          </div>
        )}

        <button
          aria-busy={busy || undefined}
          className="flex min-h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#0d2734] px-4 py-2.5 text-base font-semibold text-white transition-all hover:bg-[#16394a] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-70 dark:focus-visible:ring-offset-slate-950"
          disabled={busy}
          type="submit"
        >
          {busy ? (
            <>
              <span aria-hidden="true" className="material-symbols-outlined text-[20px] animate-spin">progress_activity</span>
              <span>กำลังตรวจสอบ...</span>
            </>
          ) : (
            <>
              <span aria-hidden="true" className="material-symbols-outlined text-[20px]">login</span>
              <span>เข้าสู่ระบบ</span>
            </>
          )}
        </button>
      </form>

      <DividerWithLabel>หรือทดลองขั้นตอน SSO</DividerWithLabel>
      <OAuthButtons busyProvider={busyProvider} disabled={busy} onSocialLogin={handleSocial} />

      <div className="mt-6 rounded-lg border border-dashed border-teal-300 bg-teal-50/60 p-3 text-xs text-teal-900 dark:border-teal-900 dark:bg-teal-950/30 dark:text-teal-200">
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-start gap-2">
            <span aria-hidden="true" className="material-symbols-outlined mt-0.5 text-[18px]">science</span>
            <div>
              <p className="font-semibold">บัญชีทดสอบสำหรับ Demo</p>
              <p className="mt-0.5">ใช้สำหรับทดสอบระบบ ไม่ใช่ข้อมูลจริง</p>
            </div>
          </div>
          <button
            aria-expanded={showDemoCredentials}
            className="rounded-md px-2 py-1 font-semibold text-teal-800 hover:bg-white/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-teal-200 dark:hover:bg-slate-900"
            onClick={() => setShowDemoCredentials((v) => !v)}
            type="button"
          >
            {showDemoCredentials ? 'ซ่อน' : 'ดูบัญชี'}
          </button>
        </div>
        {showDemoCredentials && (
          <div className="mt-2 space-y-1.5 text-[11px] leading-relaxed">
            <p><strong>Demo (นักสังคมสงเคราะห์):</strong> demo@h2l.clinic / Demo1234!</p>
            <p><strong>Supervisor (เปิด 2FA):</strong> supervisor@h2l.clinic / Super1234!</p>
            <button
              className="mt-2 inline-flex items-center gap-1.5 rounded-md bg-teal-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-teal-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-1"
              onClick={handleDemoFill}
              type="button"
            >
              <span aria-hidden="true" className="material-symbols-outlined text-[15px]">auto_fix</span>
              กรอกข้อมูล Demo ให้อัตโนมัติ
            </button>
          </div>
        )}
      </div>

      <p className="mt-6 text-center text-sm text-on-surface-variant">
        ยังไม่มีบัญชี?{' '}
        <button
          className="font-semibold text-teal-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 rounded dark:text-teal-300"
          onClick={() => onNavigate?.('register')}
          type="button"
        >
          สมัครสมาชิก
        </button>
      </p>

      <p className="mt-3 text-center text-[11px] text-on-surface-variant">
        การเข้าสู่ระบบถือว่าคุณยอมรับ
        <NavLink className="font-semibold text-teal-700 hover:underline dark:text-teal-300" to="/terms"> ข้อกำหนดการใช้งาน </NavLink>
        และ
        <NavLink className="font-semibold text-teal-700 hover:underline dark:text-teal-300" to="/privacy"> นโยบายความเป็นส่วนตัว</NavLink>
      </p>
    </AuthLayout>
  );
}
