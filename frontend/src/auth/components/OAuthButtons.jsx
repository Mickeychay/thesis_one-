export function OAuthButtons({ onSocialLogin, busyProvider, disabled }) {
  const providers = [
    {
      id: 'google',
      label: 'เข้าสู่ระบบด้วย Google Workspace',
      icon: (
        <svg aria-hidden="true" viewBox="0 0 24 24" className="h-5 w-5">
          <path fill="#EA4335" d="M12 11v3.2h4.5c-.2 1.2-1.4 3.4-4.5 3.4-2.7 0-4.9-2.2-4.9-5s2.2-5 4.9-5c1.5 0 2.6.6 3.2 1.2l2.2-2.1C15.9 5.4 14.1 4.6 12 4.6 7.8 4.6 4.4 8 4.4 12.2S7.8 19.8 12 19.8c6.9 0 7.6-6 7.6-7.3v-.5z"/>
          <path fill="#34A853" d="M4.4 11.4h7.6v2.8H7c.3 1.6 1.7 2.8 3.4 2.8v2.3c-3.2 0-5.6-2.5-5.6-5.7 0-1 .2-1.6.6-2.2z" opacity=".0"/>
          <path fill="#FBBC05" d="M12 4.6c2 0 3.5.7 4.5 1.7l-2.2 2.1c-.6-.5-1.4-.9-2.3-.9-2 0-3.7 1.4-4.3 3.3L4.4 9.4C5.4 6.7 8.4 4.6 12 4.6z"/>
          <path fill="#4285F4" d="M19.6 12.5c0 .6-.1 1.2-.2 1.7H12v-3.2h4.5c.2.6.3 1.2.3 1.5z"/>
        </svg>
      ),
    },
    {
      id: 'hospital',
      label: 'เข้าสู่ระบบผ่าน SSO โรงพยาบาล',
      icon: (
        <span aria-hidden="true" className="material-symbols-outlined text-[20px] text-[#0e7490]">local_hospital</span>
      ),
    },
  ];

  return (
    <div className="space-y-2">
      {providers.map((provider) => {
        const busy = busyProvider === provider.id;
        return (
          <button
            key={provider.id}
            aria-busy={busy || undefined}
            className="flex min-h-12 w-full items-center justify-center gap-3 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-on-surface transition-all hover:border-slate-400 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800"
            disabled={disabled || Boolean(busyProvider)}
            onClick={() => onSocialLogin?.(provider.id)}
            type="button"
          >
            {busy ? (
              <span aria-hidden="true" className="material-symbols-outlined text-[20px] animate-spin">progress_activity</span>
            ) : (
              provider.icon
            )}
            <span>{provider.label}</span>
          </button>
        );
      })}
    </div>
  );
}

export function DividerWithLabel({ children }) {
  return (
    <div className="my-5 flex items-center gap-3 text-xs uppercase tracking-wider text-on-surface-variant" role="separator">
      <span aria-hidden="true" className="h-px flex-1 bg-slate-200 dark:bg-slate-800" />
      <span>{children}</span>
      <span aria-hidden="true" className="h-px flex-1 bg-slate-200 dark:bg-slate-800" />
    </div>
  );
}
