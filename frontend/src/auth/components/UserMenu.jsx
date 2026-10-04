import { useEffect, useRef, useState } from 'react';
import { useAuth } from '../AuthContext.jsx';
import { formatRole } from '../mockAuthApi.js';

function initials(name) {
  if (!name) return '?';
  const parts = String(name).trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

export function UserMenu() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const containerRef = useRef(null);
  const menuButtonRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const handleClickOutside = (event) => {
      if (!containerRef.current?.contains(event.target)) setOpen(false);
    };
    const handleEscape = (event) => {
      if (event.key === 'Escape') {
        setOpen(false);
        window.requestAnimationFrame(() => menuButtonRef.current?.focus());
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleEscape);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleEscape);
    };
  }, [open]);

  if (!user) return null;

  const lastLogin = user.lastLoginAt ? new Date(user.lastLoginAt) : null;
  const lastLoginLabel = lastLogin
    ? lastLogin.toLocaleString('th-TH', { dateStyle: 'medium', timeStyle: 'short' })
    : '—';

  return (
    <div className="relative" ref={containerRef}>
      <button
        aria-expanded={open}
        aria-haspopup="menu"
        aria-label={`เมนูผู้ใช้งาน: ${user.fullName}`}
        className="flex min-h-11 items-center gap-2 rounded-lg pl-2 pr-2.5 transition-colors hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 dark:hover:bg-slate-800 sm:pl-2"
        onClick={() => setOpen((v) => !v)}
        ref={menuButtonRef}
        type="button"
      >
        <span
          aria-hidden="true"
          className="flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold text-white shadow-sm"
          style={{ backgroundColor: user.avatarColor || '#0d9488' }}
        >
          {initials(user.fullName)}
        </span>
        <span className="hidden text-left md:block">
          <span className="block max-w-[140px] truncate text-sm font-semibold text-on-surface">{user.fullName}</span>
          <span className="block text-[11px] text-on-surface-variant">{formatRole(user.role)}</span>
        </span>
        <span aria-hidden="true" className={`material-symbols-outlined text-[18px] text-slate-500 transition-transform ${open ? 'rotate-180' : ''} dark:text-slate-400`}>expand_more</span>
      </button>

      {open && (
        <div
          className="absolute right-0 z-50 mt-2 w-72 origin-top-right overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl shadow-slate-900/10 dark:border-slate-700 dark:bg-slate-900"
          role="menu"
        >
          <div className="border-b border-slate-100 p-4 dark:border-slate-800">
            <div className="flex items-start gap-3">
              <span
                aria-hidden="true"
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-sm font-bold text-white shadow-sm"
                style={{ backgroundColor: user.avatarColor || '#0d9488' }}
              >
                {initials(user.fullName)}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate font-semibold text-on-surface">{user.fullName}</p>
                <p className="truncate text-xs text-on-surface-variant">{user.email}</p>
                <span className="mt-1.5 inline-flex items-center gap-1 rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-800 dark:bg-teal-950/50 dark:text-teal-200">
                  <span aria-hidden="true" className="material-symbols-outlined text-[12px]">{user.twoFactorEnabled ? 'verified_user' : 'shield'}</span>
                  {formatRole(user.role)}
                </span>
              </div>
            </div>
          </div>

          <div className="border-b border-slate-100 px-4 py-3 text-xs text-on-surface-variant dark:border-slate-800">
            <dl className="grid grid-cols-3 gap-2">
              <div className="col-span-3 grid grid-cols-[110px_1fr] items-center gap-2">
                <dt className="text-on-surface-variant">หน่วยงาน</dt>
                <dd className="truncate font-medium text-on-surface">{user.organization || '—'}</dd>
              </div>
              <div className="col-span-3 grid grid-cols-[110px_1fr] items-center gap-2">
                <dt className="text-on-surface-variant">ใบประกอบวิชาชีพ</dt>
                <dd className="truncate font-medium text-on-surface">{user.licenseNumber || '—'}</dd>
              </div>
              <div className="col-span-3 grid grid-cols-[110px_1fr] items-center gap-2">
                <dt className="text-on-surface-variant">เข้าสู่ระบบล่าสุด</dt>
                <dd className="font-medium text-on-surface">{lastLoginLabel}</dd>
              </div>
            </dl>
          </div>

          <div className="p-1.5" role="none">
            <MenuItem icon="account_circle" label="ข้อมูลส่วนตัว" disabled />
            <MenuItem icon="shield_lock" label="เปลี่ยนรหัสผ่าน" disabled />
            <MenuItem icon="verified_user" label="ตั้งค่า 2FA" disabled />
            <MenuItem icon="help" label="ศูนย์ช่วยเหลือ" disabled />
            <div className="my-1 h-px bg-slate-100 dark:bg-slate-800" />
            <button
              className="flex w-full items-center gap-3 rounded-md px-3 py-2.5 text-sm font-semibold text-red-700 hover:bg-red-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-600 focus-visible:ring-offset-2 dark:text-red-300 dark:hover:bg-red-950/40"
              onClick={async () => {
                setOpen(false);
                await logout();
                window.location.reload();
              }}
              role="menuitem"
              type="button"
            >
              <span aria-hidden="true" className="material-symbols-outlined text-[19px]">logout</span>
              <span>ออกจากระบบ</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function MenuItem({ icon, label, disabled }) {
  return (
    <button
      className="flex w-full items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium text-on-surface hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60 dark:hover:bg-slate-800"
      disabled={disabled}
      role="menuitem"
      type="button"
    >
      <span aria-hidden="true" className="material-symbols-outlined text-[19px] text-slate-500 dark:text-slate-400">{icon}</span>
      <span className="flex-1 text-left">{label}</span>
      {disabled && <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-500 dark:bg-slate-800 dark:text-slate-400">เร็วๆ นี้</span>}
    </button>
  );
}
