import { useMemo, useState } from 'react';
import { useAuth } from '../AuthContext.jsx';
import { AuthLayout } from '../components/AuthLayout.jsx';
import { AuthSidePanel } from '../components/AuthSidePanel.jsx';
import { FieldError, Label, PasswordInput, TextInput } from '../components/FormControls.jsx';
import { scorePassword } from '../components/FormControls.jsx';
import { NavLink } from '../components/NavLinkShim.jsx';

const ROLE_OPTIONS = [
  { id: 'social_worker', label: 'นักสังคมสงเคราะห์', icon: 'volunteer_activism' },
  { id: 'supervisor', label: 'ผู้ควบคุมงาน', icon: 'supervisor_account' },
  { id: 'researcher', label: 'นักวิจัย / ผู้ประเมิน', icon: 'biotech' },
];

export function RegisterPage({ onNavigate }) {
  const { register, validators } = useAuth();
  const [form, setForm] = useState({
    fullName: '',
    email: '',
    organization: '',
    licenseNumber: '',
    role: 'social_worker',
    password: '',
    confirmPassword: '',
    enableTwoFactor: true,
    acceptTerms: false,
  });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const strength = useMemo(() => scorePassword(form.password), [form.password]);

  const update = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));

  const validate = () => {
    const next = {
      fullName: validators.fullName(form.fullName),
      email: validators.email(form.email),
      organization: validators.organization(form.organization),
      licenseNumber: validators.licenseNumber(form.licenseNumber),
      password: validators.password(form.password),
      confirmPassword: validators.confirmPassword(form.confirmPassword, form.password),
    };
    if (!form.acceptTerms) next.acceptTerms = 'กรุณายอมรับข้อกำหนดการใช้งาน';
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
      await register({
        fullName: form.fullName,
        email: form.email.trim(),
        organization: form.organization,
        licenseNumber: form.licenseNumber,
        role: form.role,
        password: form.password,
        enableTwoFactor: form.enableTwoFactor,
      });
      onNavigate?.('app');
    } catch (err) {
      setFormError(err.message || 'ไม่สามารถสมัครสมาชิกได้');
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthLayout
      sidePanel={<AuthSidePanel />}
      footerNote={<span>บัญชีสาธิตสร้างและใช้งานในเบราว์เซอร์นี้ได้ทันที ไม่มีการส่งข้อมูลให้หน่วยงานตรวจสอบ</span>}
    >
      <header className="mb-6">
        <p className="text-xs font-semibold uppercase tracking-wider text-teal-700 dark:text-teal-300">สมัครสมาชิกใหม่</p>
        <h2 className="mt-1 font-headline text-2xl font-bold text-on-surface">สร้างบัญชีผู้ใช้งาน H2L</h2>
        <p className="mt-1.5 text-sm text-on-surface-variant">
          สำหรับนักสังคมสงเคราะห์ ผู้ควบคุมงาน และนักวิจัยที่ได้รับอนุญาตจากหน่วยงาน
        </p>
      </header>

      <form noValidate className="space-y-4" onSubmit={handleSubmit}>
        <fieldset className="space-y-2">
          <legend className="mb-1 text-sm font-semibold text-on-surface">ประเภทผู้ใช้งาน</legend>
          <div className="grid gap-2 sm:grid-cols-3">
            {ROLE_OPTIONS.map((role) => {
              const active = form.role === role.id;
              return (
                <button
                  aria-pressed={active}
                  className={`flex min-h-12 items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 ${
                    active
                      ? 'border-teal-600 bg-teal-50 text-teal-900 dark:bg-teal-950/40 dark:text-teal-100'
                      : 'border-slate-200 bg-white text-on-surface hover:border-slate-300 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800'
                  }`}
                  key={role.id}
                  onClick={() => update('role', role.id)}
                  type="button"
                >
                  <span aria-hidden="true" className="material-symbols-outlined text-[19px]">{role.icon}</span>
                  <span>{role.label}</span>
                </button>
              );
            })}
          </div>
        </fieldset>

        <div>
          <Label htmlFor="reg-name" required>ชื่อ-นามสกุล</Label>
          <TextInput
            autoComplete="name"
            id="reg-name"
            invalid={Boolean(errors.fullName)}
            leadingIcon="person"
            onBlur={() => setErrors((prev) => ({ ...prev, fullName: validators.fullName(form.fullName) }))}
            onChange={(event) => update('fullName', event.target.value)}
            placeholder="นาย/นาง/นางสาว ชื่อ นามสกุล"
            value={form.fullName}
          />
          <FieldError id="reg-name-error">{errors.fullName}</FieldError>
        </div>

        <div>
          <Label htmlFor="reg-email" required hint="(ใช้อีเมลองค์กร)">อีเมล</Label>
          <TextInput
            autoComplete="email"
            id="reg-email"
            inputMode="email"
            invalid={Boolean(errors.email)}
            leadingIcon="mail"
            onBlur={() => setErrors((prev) => ({ ...prev, email: validators.email(form.email) }))}
            onChange={(event) => update('email', event.target.value)}
            placeholder="name@hospital.go.th"
            value={form.email}
          />
          <FieldError id="reg-email-error">{errors.email}</FieldError>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <Label htmlFor="reg-org" required>หน่วยงาน</Label>
            <TextInput
              autoComplete="organization"
              id="reg-org"
              invalid={Boolean(errors.organization)}
              leadingIcon="apartment"
              onBlur={() => setErrors((prev) => ({ ...prev, organization: validators.organization(form.organization) }))}
              onChange={(event) => update('organization', event.target.value)}
              placeholder="โรงพยาบาล/คณะ/ศูนย์"
              value={form.organization}
            />
            <FieldError id="reg-org-error">{errors.organization}</FieldError>
          </div>
          <div>
            <Label htmlFor="reg-license" required hint="(ใบประกอบวิชาชีพ)">เลขใบอนุญาต</Label>
            <TextInput
              autoComplete="off"
              id="reg-license"
              invalid={Boolean(errors.licenseNumber)}
              leadingIcon="badge"
              onBlur={() => setErrors((prev) => ({ ...prev, licenseNumber: validators.licenseNumber(form.licenseNumber) }))}
              onChange={(event) => update('licenseNumber', event.target.value)}
              placeholder="เช่น SW-12345"
              value={form.licenseNumber}
            />
            <FieldError id="reg-license-error">{errors.licenseNumber}</FieldError>
          </div>
        </div>

        <div>
          <Label htmlFor="reg-password" required>ตั้งรหัสผ่าน</Label>
          <div className="relative">
            <PasswordInput
              autoComplete="new-password"
              id="reg-password"
              invalid={Boolean(errors.password)}
              onBlur={() => setErrors((prev) => ({ ...prev, password: validators.password(form.password) }))}
              onChange={(event) => update('password', event.target.value)}
              placeholder="อย่างน้อย 8 ตัว มีตัวอักษรและตัวเลข"
              showStrength
              type={showPassword ? 'text' : 'password'}
              value={form.password}
            />
            <button
              aria-label={showPassword ? 'ซ่อนรหัสผ่าน' : 'แสดงรหัสผ่าน'}
              className="absolute right-3 top-6 -translate-y-1/2 flex h-9 w-9 items-center justify-center rounded-md text-slate-500 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:text-slate-400 dark:hover:bg-slate-800"
              onClick={() => setShowPassword((v) => !v)}
              type="button"
            >
              <span aria-hidden="true" className="material-symbols-outlined text-[19px]">
                {showPassword ? 'visibility_off' : 'visibility'}
              </span>
            </button>
          </div>
          <FieldError id="reg-password-error">{errors.password}</FieldError>
        </div>

        <div>
          <Label htmlFor="reg-confirm" required>ยืนยันรหัสผ่าน</Label>
          <PasswordInput
            autoComplete="new-password"
            id="reg-confirm"
            invalid={Boolean(errors.confirmPassword)}
            onBlur={() => setErrors((prev) => ({ ...prev, confirmPassword: validators.confirmPassword(form.confirmPassword, form.password) }))}
            onChange={(event) => update('confirmPassword', event.target.value)}
            placeholder="กรอกรหัสผ่านอีกครั้ง"
            value={form.confirmPassword}
          />
          <FieldError id="reg-confirm-error">{errors.confirmPassword}</FieldError>
        </div>

        <label className="flex min-h-11 cursor-pointer items-start gap-3 rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm hover:border-slate-300 dark:border-slate-700 dark:bg-slate-900 dark:hover:border-slate-600">
          <span className="relative mt-0.5 inline-flex shrink-0">
            <input
              checked={form.enableTwoFactor}
              className="peer sr-only"
              onChange={(event) => update('enableTwoFactor', event.target.checked)}
              type="checkbox"
            />
            <span className="h-5 w-5 rounded border border-slate-300 bg-white transition-colors peer-checked:border-teal-600 peer-checked:bg-teal-600 peer-focus-visible:ring-2 peer-focus-visible:ring-teal-600 peer-focus-visible:ring-offset-2 dark:border-slate-600 dark:bg-slate-900" />
            <span aria-hidden="true" className="pointer-events-none absolute inset-0 flex items-center justify-center text-white opacity-0 transition-opacity peer-checked:opacity-100">
              <span className="material-symbols-outlined text-[16px]">check</span>
            </span>
          </span>
          <span>
            <span className="font-semibold text-on-surface">เปิดใช้งาน Two-Factor Authentication (2FA)</span>
            <span className="block text-xs text-on-surface-variant">ทดลองขั้นตอนยืนยันรหัสในเบราว์เซอร์ ไม่มีการส่ง OTP ไปยังบริการภายนอก</span>
          </span>
        </label>

        <label className="flex min-h-11 cursor-pointer items-start gap-3 rounded-lg border border-transparent px-1 text-sm text-on-surface hover:border-slate-200 dark:hover:border-slate-800">
          <span className="relative mt-0.5 inline-flex shrink-0">
            <input
              checked={form.acceptTerms}
              className="peer sr-only"
              onChange={(event) => update('acceptTerms', event.target.checked)}
              type="checkbox"
            />
            <span className="h-5 w-5 rounded border border-slate-300 bg-white transition-colors peer-checked:border-teal-600 peer-checked:bg-teal-600 peer-focus-visible:ring-2 peer-focus-visible:ring-teal-600 peer-focus-visible:ring-offset-2 dark:border-slate-600 dark:bg-slate-900" />
            <span aria-hidden="true" className="pointer-events-none absolute inset-0 flex items-center justify-center text-white opacity-0 transition-opacity peer-checked:opacity-100">
              <span className="material-symbols-outlined text-[16px]">check</span>
            </span>
          </span>
          <span>
            ฉันได้อ่านและยอมรับ
            <NavLink className="font-semibold text-teal-700 hover:underline dark:text-teal-300" to="/terms"> ข้อกำหนดการใช้งาน </NavLink>
            และ
            <NavLink className="font-semibold text-teal-700 hover:underline dark:text-teal-300" to="/privacy"> ข้อมูลความเป็นส่วนตัวของรุ่นสาธิต</NavLink>
          </span>
        </label>
        <FieldError id="reg-terms-error">{errors.acceptTerms}</FieldError>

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
              <span>กำลังสร้างบัญชี...</span>
            </>
          ) : (
            <>
              <span aria-hidden="true" className="material-symbols-outlined text-[20px]">person_add</span>
              <span>สร้างบัญชีผู้ใช้งาน</span>
            </>
          )}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-on-surface-variant">
        มีบัญชีอยู่แล้ว?{' '}
        <button
          className="font-semibold text-teal-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 rounded dark:text-teal-300"
          onClick={() => onNavigate?.('login')}
          type="button"
        >
          เข้าสู่ระบบ
        </button>
      </p>
    </AuthLayout>
  );
}
