export function FieldError({ id, children }) {
  if (!children) return null;
  return (
    <p id={id} className="mt-1.5 flex items-start gap-1.5 text-xs font-medium text-red-700 dark:text-red-300" role="alert">
      <span aria-hidden="true" className="material-symbols-outlined mt-[1px] text-[14px]">error</span>
      <span>{children}</span>
    </p>
  );
}

export function FieldHint({ children }) {
  if (!children) return null;
  return <p className="mt-1.5 text-xs text-on-surface-variant">{children}</p>;
}

export function Label({ htmlFor, required, children, hint }) {
  return (
    <label className="mb-1.5 block text-sm font-semibold text-on-surface" htmlFor={htmlFor}>
      {children}
      {required && <span aria-hidden="true" className="ml-1 text-red-600">*</span>}
      {hint && <span className="ml-1 text-xs font-normal text-on-surface-variant">{hint}</span>}
    </label>
  );
}

export function TextInput({ id, type = 'text', autoComplete, value, onChange, onBlur, invalid, leadingIcon, trailingIcon, placeholder, inputMode, maxLength, autoFocus, ...rest }) {
  const invalidRing = invalid
    ? 'border-red-500 focus:border-red-600 focus:ring-red-500/30'
    : 'border-slate-300 focus:border-teal-600 focus:ring-teal-500/30 dark:border-slate-700';
  return (
    <div className={`relative flex items-center rounded-lg border bg-white transition-all focus-within:ring-2 dark:bg-slate-950 ${invalidRing}`}>
      {leadingIcon && (
        <span aria-hidden="true" className="material-symbols-outlined ml-3 shrink-0 text-[20px] text-slate-400">
          {leadingIcon}
        </span>
      )}
      <input
        aria-invalid={invalid || undefined}
        autoComplete={autoComplete}
        autoFocus={autoFocus}
        className="min-h-12 min-w-0 w-full rounded-lg border-0 bg-transparent px-3 py-2 text-base text-on-surface placeholder:text-slate-400 focus:outline-none focus:ring-0 disabled:cursor-not-allowed disabled:opacity-60"
        id={id}
        inputMode={inputMode}
        maxLength={maxLength}
        onBlur={onBlur}
        onChange={onChange}
        placeholder={placeholder}
        type={type}
        value={value}
        {...rest}
      />
      {trailingIcon && (
        <span aria-hidden="true" className="material-symbols-outlined mr-3 shrink-0 text-[20px] text-slate-400">
          {trailingIcon}
        </span>
      )}
    </div>
  );
}

export function PasswordInput({ id, value, onChange, onBlur, invalid, autoComplete = 'current-password', placeholder, autoFocus, showStrength = false, type = 'password' }) {
  return (
    <div className="space-y-2">
      <div className={`flex items-center rounded-lg border bg-white transition-all focus-within:ring-2 dark:bg-slate-950 ${
        invalid
          ? 'border-red-500 focus:border-red-600 focus:ring-red-500/30'
          : 'border-slate-300 focus:border-teal-600 focus:ring-teal-500/30 dark:border-slate-700'
      }`}>
        <span aria-hidden="true" className="material-symbols-outlined ml-3 shrink-0 text-[20px] text-slate-400">lock</span>
        <input
          aria-invalid={invalid || undefined}
          autoComplete={autoComplete}
          autoFocus={autoFocus}
          className="min-h-12 min-w-0 w-full rounded-lg border-0 bg-transparent py-2 pl-3 pr-12 text-base text-on-surface placeholder:text-slate-400 focus:outline-none focus:ring-0"
          id={id}
          onBlur={onBlur}
          onChange={onChange}
          placeholder={placeholder}
          type={type}
          value={value}
        />
      </div>
      {showStrength && <PasswordStrengthMeter password={value} />}
    </div>
  );
}

export function PasswordStrengthMeter({ password }) {
  if (!password) return null;
  const score = scorePassword(password);
  const levels = [
    { label: 'อ่อนมาก', color: 'bg-red-500', text: 'text-red-700 dark:text-red-300' },
    { label: 'อ่อน', color: 'bg-orange-500', text: 'text-orange-700 dark:text-orange-300' },
    { label: 'ปานกลาง', color: 'bg-amber-500', text: 'text-amber-700 dark:text-amber-300' },
    { label: 'ดี', color: 'bg-teal-500', text: 'text-teal-700 dark:text-teal-300' },
    { label: 'ดีมาก', color: 'bg-emerald-600', text: 'text-emerald-700 dark:text-emerald-300' },
  ];
  const level = levels[Math.min(score, levels.length - 1)];
  return (
    <div className="space-y-1.5" aria-live="polite">
      <div className="flex h-1.5 gap-1.5">
        {levels.map((_, idx) => (
          <div
            key={idx}
            aria-hidden="true"
            className={`flex-1 rounded-sm transition-colors ${idx <= score ? level.color : 'bg-slate-200 dark:bg-slate-800'}`}
          />
        ))}
      </div>
      <p className={`text-xs font-medium ${level.text}`}>ความแข็งแรงของรหัสผ่าน: {level.label}</p>
    </div>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function scorePassword(value) {
  if (!value) return 0;
  let score = 0;
  if (value.length >= 8) score += 1;
  if (value.length >= 12) score += 1;
  if (/[A-Z]/.test(value) && /[a-z]/.test(value)) score += 1;
  if (/[0-9]/.test(value)) score += 1;
  if (/[^A-Za-z0-9]/.test(value)) score += 1;
  return Math.min(score, 4);
}
