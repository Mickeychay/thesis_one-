// Mock user store + auth API. In-memory only; persists to localStorage so
// the demo survives a page reload. Replace with a real backend (FastAPI + JWT
// + bcrypt) by swapping `authApi` with fetch calls to /api/auth/*.

const STORAGE_KEYS = {
  users: 'h2l.mockAuth.users.v1',
  session: 'h2l.mockAuth.session.v1',
  otp: 'h2l.mockAuth.otp.v1',
};

const DEFAULT_USERS = [
  {
    id: 'usr_demo_001',
    email: 'demo@h2l.clinic',
    password: 'Demo1234!',
    fullName: 'นพ. สมชาย ใจดี',
    role: 'social_worker',
    organization: 'โรงพยาบาลรามาธิบดี',
    licenseNumber: 'SW-10245',
    avatarColor: '#0d9488',
    createdAt: '2026-09-01T08:00:00.000Z',
    lastLoginAt: null,
    twoFactorEnabled: false,
  },
  {
    id: 'usr_demo_002',
    email: 'supervisor@h2l.clinic',
    password: 'Super1234!',
    fullName: 'ดร. ปาริชาต ศรีสุข',
    role: 'supervisor',
    organization: 'คณะสังคมสงเคราะห์ศาสตร์ มหาวิทยาลัยธรรมศาสตร์',
    licenseNumber: 'SW-00021',
    avatarColor: '#0e7490',
    createdAt: '2026-08-15T08:00:00.000Z',
    lastLoginAt: null,
    twoFactorEnabled: true,
  },
];

function readUsers() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEYS.users);
    if (!raw) return DEFAULT_USERS.slice();
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed) || parsed.length === 0) return DEFAULT_USERS.slice();
    return parsed;
  } catch {
    return DEFAULT_USERS.slice();
  }
}

function writeUsers(users) {
  try {
    window.localStorage.setItem(STORAGE_KEYS.users, JSON.stringify(users));
  } catch {
    // localStorage may be unavailable (private mode); fall back silently.
  }
}

function readSession() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEYS.session);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed?.token || !parsed?.user) return null;
    if (parsed.expiresAt && new Date(parsed.expiresAt).getTime() < Date.now()) {
      window.localStorage.removeItem(STORAGE_KEYS.session);
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

function writeSession(session) {
  try {
    if (session) {
      window.localStorage.setItem(STORAGE_KEYS.session, JSON.stringify(session));
    } else {
      window.localStorage.removeItem(STORAGE_KEYS.session);
    }
  } catch {
    // ignore
  }
}

function readOtp() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEYS.otp);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed?.code || !parsed?.expiresAt) return null;
    if (new Date(parsed.expiresAt).getTime() < Date.now()) {
      window.localStorage.removeItem(STORAGE_KEYS.otp);
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

function writeOtp(record) {
  try {
    if (record) {
      window.localStorage.setItem(STORAGE_KEYS.otp, JSON.stringify(record));
    } else {
      window.localStorage.removeItem(STORAGE_KEYS.otp);
    }
  } catch {
    // ignore
  }
}

function delay(ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

function makeToken() {
  // Not a real JWT — just a recognizable opaque token for the demo.
  const head = btoa(`h2l.${Date.now()}.${Math.random().toString(36).slice(2)}`);
  return `mock.${head.replace(/[^A-Za-z0-9]/g, '').slice(0, 40)}.${Math.random().toString(36).slice(2, 12)}`;
}

function makeOtp() {
  return String(Math.floor(100000 + Math.random() * 900000));
}

function publicUser(user) {
  if (!user) return null;
  // Never return password / OTP to callers.
  const { password: _password, ...safe } = user;
  return safe;
}

function loadFresh() {
  // Bootstrap: if the store is empty, write defaults so login works on first visit.
  const existing = readUsers();
  if (!existing.length) {
    writeUsers(DEFAULT_USERS);
    return DEFAULT_USERS.slice();
  }
  // Ensure the demo accounts always exist alongside any registered users.
  let changed = false;
  const merged = existing.slice();
  DEFAULT_USERS.forEach((demo) => {
    if (!merged.some((u) => u.email.toLowerCase() === demo.email.toLowerCase())) {
      merged.push(demo);
      changed = true;
    }
  });
  if (changed) writeUsers(merged);
  return merged;
}

const VALIDATION = {
  email: (value) => {
    if (!value) return 'กรุณากรอกอีเมล';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return 'รูปแบบอีเมลไม่ถูกต้อง';
    return null;
  },
  password: (value) => {
    if (!value) return 'กรุณากรอกรหัสผ่าน';
    if (value.length < 8) return 'รหัสผ่านต้องมีอย่างน้อย 8 ตัวอักษร';
    if (!/[A-Za-z]/.test(value)) return 'ต้องมีตัวอักษรภาษาอังกฤษอย่างน้อย 1 ตัว';
    if (!/[0-9]/.test(value)) return 'ต้องมีตัวเลขอย่างน้อย 1 ตัว';
    return null;
  },
  fullName: (value) => {
    if (!value || value.trim().length < 2) return 'กรุณากรอกชื่อ-นามสกุลให้ครบถ้วน';
    return null;
  },
  organization: (value) => {
    if (!value || value.trim().length < 2) return 'กรุณากรอกหน่วยงาน';
    return null;
  },
  licenseNumber: (value) => {
    if (!value || value.trim().length < 3) return 'กรุณากรอกเลขใบประกอบวิชาชีพ';
    return null;
  },
  confirmPassword: (value, password) => {
    if (!value) return 'กรุณายืนยันรหัสผ่าน';
    if (value !== password) return 'รหัสผ่านยืนยันไม่ตรงกัน';
    return null;
  },
  otp: (value) => {
    if (!value) return 'กรุณากรอกรหัส OTP 6 หลัก';
    if (!/^\d{6}$/.test(value)) return 'รหัส OTP ต้องเป็นตัวเลข 6 หลัก';
    return null;
  },
};

export const authApi = {
  validators: VALIDATION,

  async login({ email, password, rememberDevice }) {
    await delay(700);
    const users = loadFresh();
    const normalizedEmail = String(email || '').trim().toLowerCase();
    const user = users.find((u) => u.email.toLowerCase() === normalizedEmail);
    if (!user) {
      const error = new Error('ไม่พบบัญชีผู้ใช้นี้ในระบบ');
      error.code = 'USER_NOT_FOUND';
      throw error;
    }
    if (user.password !== password) {
      const error = new Error('อีเมลหรือรหัสผ่านไม่ถูกต้อง');
      error.code = 'INVALID_CREDENTIALS';
      throw error;
    }
    if (user.twoFactorEnabled) {
      const code = makeOtp();
      const otpRecord = {
        userId: user.id,
        code,
        expiresAt: new Date(Date.now() + 5 * 60 * 1000).toISOString(),
        attempts: 0,
        createdAt: new Date().toISOString(),
      };
      writeOtp(otpRecord);
      return {
        status: '2fa_required',
        hint: `รหัส OTP สำหรับทดสอบ: ${code} (หมดอายุใน 5 นาที)`,
        pendingUser: { id: user.id, email: user.email },
      };
    }
    return this._finalize({ user, rememberDevice: Boolean(rememberDevice) });
  },

  async loginWithOtp({ userId, code, rememberDevice }) {
    await delay(500);
    const record = readOtp();
    if (!record || record.userId !== userId) {
      const error = new Error('เซสชัน OTP หมดอายุ กรุณาขอรหัสใหม่');
      error.code = 'OTP_EXPIRED';
      throw error;
    }
    if (record.code !== String(code)) {
      record.attempts = (record.attempts || 0) + 1;
      writeOtp(record);
      if (record.attempts >= 5) {
        writeOtp(null);
        const error = new Error('พยายามยืนยัน OTP เกินจำนวนครั้งที่กำหนด กรุณาขอรหัสใหม่');
        error.code = 'OTP_LOCKED';
        throw error;
      }
      const error = new Error(`รหัส OTP ไม่ถูกต้อง (เหลืออีก ${5 - record.attempts} ครั้ง)`);
      error.code = 'OTP_INVALID';
      throw error;
    }
    writeOtp(null);
    const users = loadFresh();
    const user = users.find((u) => u.id === userId);
    if (!user) {
      const error = new Error('ไม่พบบัญชีผู้ใช้');
      error.code = 'USER_NOT_FOUND';
      throw error;
    }
    return this._finalize({ user, rememberDevice: Boolean(rememberDevice) });
  },

  async resendOtp({ userId }) {
    await delay(400);
    const users = loadFresh();
    const user = users.find((u) => u.id === userId);
    if (!user) {
      const error = new Error('ไม่พบบัญชีผู้ใช้');
      error.code = 'USER_NOT_FOUND';
      throw error;
    }
    const code = makeOtp();
    const otpRecord = {
      userId: user.id,
      code,
      expiresAt: new Date(Date.now() + 5 * 60 * 1000).toISOString(),
      attempts: 0,
      createdAt: new Date().toISOString(),
    };
    writeOtp(otpRecord);
    return {
      hint: `รหัส OTP ใหม่: ${code} (หมดอายุใน 5 นาที)`,
      expiresAt: otpRecord.expiresAt,
    };
  },

  async register(payload) {
    await delay(800);
    const users = loadFresh();
    const email = String(payload.email || '').trim().toLowerCase();
    if (users.some((u) => u.email.toLowerCase() === email)) {
      const error = new Error('อีเมลนี้ถูกใช้งานแล้ว กรุณาใช้อีเมลอื่นหรือเข้าสู่ระบบ');
      error.code = 'EMAIL_TAKEN';
      throw error;
    }
    if (payload.licenseNumber && users.some((u) => u.licenseNumber === payload.licenseNumber)) {
      const error = new Error('เลขใบประกอบวิชาชีพนี้ถูกใช้งานแล้ว');
      error.code = 'LICENSE_TAKEN';
      throw error;
    }
    const newUser = {
      id: `usr_${Date.now().toString(36)}`,
      email,
      password: payload.password,
      fullName: payload.fullName.trim(),
      role: payload.role || 'social_worker',
      organization: payload.organization.trim(),
      licenseNumber: payload.licenseNumber.trim(),
      avatarColor: ['#0d9488', '#0e7490', '#6366f1', '#a855f7', '#f59e0b'][Math.floor(Math.random() * 5)],
      createdAt: new Date().toISOString(),
      lastLoginAt: null,
      twoFactorEnabled: Boolean(payload.enableTwoFactor),
    };
    users.push(newUser);
    writeUsers(users);
    return this._finalize({ user: newUser, rememberDevice: false });
  },

  async forgotPassword({ email }) {
    await delay(700);
    const users = loadFresh();
    const normalizedEmail = String(email || '').trim().toLowerCase();
    const user = users.find((u) => u.email.toLowerCase() === normalizedEmail);
    // Don't reveal whether the email exists — always respond with success-ish,
    // but include a hint when we have a known demo account.
    if (user) {
      return {
        hint: 'ตรวจพบบัญชีสาธิตในเบราว์เซอร์นี้ สามารถทดลองตั้งรหัสผ่านใหม่ได้ด้านล่าง ไม่มีการส่งอีเมล',
        demoHint: normalizedEmail === 'demo@h2l.clinic'
          ? 'บัญชีทดสอบ: ใช้รหัสผ่าน Demo1234! หรือกด "ดูรหัสผ่านตัวอย่าง" เพื่อเข้าสู่ระบบ'
          : null,
      };
    }
    return {
      hint: 'รับคำขอสำหรับขั้นตอนสาธิตแล้ว ไม่มีการส่งอีเมลหรือเชื่อมต่อระบบบัญชีภายนอก',
      demoHint: null,
    };
  },

  async resetPassword({ email, newPassword }) {
    await delay(700);
    const users = loadFresh();
    const normalizedEmail = String(email || '').trim().toLowerCase();
    const idx = users.findIndex((u) => u.email.toLowerCase() === normalizedEmail);
    if (idx === -1) {
      const error = new Error('ไม่พบบัญชีผู้ใช้');
      error.code = 'USER_NOT_FOUND';
      throw error;
    }
    users[idx] = { ...users[idx], password: newPassword };
    writeUsers(users);
    return { ok: true };
  },

  async socialLogin({ provider }) {
    await delay(900);
    // Mock SSO: pretend a successful OAuth round-trip with a fixed profile.
    const users = loadFresh();
    const email = `${provider}@sso.h2l.clinic`;
    let user = users.find((u) => u.email.toLowerCase() === email);
    if (!user) {
      user = {
        id: `usr_${provider}_${Date.now().toString(36)}`,
        email,
        password: null,
        fullName: provider === 'google' ? 'ผู้ใช้ Google Workspace' : 'ผู้ใช้โรงพยาบาล (SSO)',
        role: 'social_worker',
        organization: 'หน่วยงานที่ลงทะเบียนผ่าน SSO',
        licenseNumber: `SSO-${provider.toUpperCase()}-${Math.floor(Math.random() * 9999)}`,
        avatarColor: provider === 'google' ? '#ea4335' : '#0e7490',
        createdAt: new Date().toISOString(),
        lastLoginAt: null,
        twoFactorEnabled: false,
        ssoProvider: provider,
      };
      users.push(user);
      writeUsers(users);
    }
    return this._finalize({ user, rememberDevice: true });
  },

  async getCurrentSession() {
    return readSession();
  },

  async logout() {
    writeSession(null);
    return { ok: true };
  },

  async _finalize({ user, rememberDevice }) {
    const token = makeToken();
    const sessionLifetimeMs = (rememberDevice ? 30 * 24 : 8) * 60 * 60 * 1000;
    const lastLoginAt = new Date().toISOString();
    const expiresAt = new Date(Date.now() + sessionLifetimeMs).toISOString();
    const session = {
      token,
      expiresAt,
      rememberDevice: Boolean(rememberDevice),
      user: publicUser({ ...user, lastLoginAt }),
    };
    writeSession(session);
    // Update lastLoginAt
    const users = loadFresh();
    const idx = users.findIndex((u) => u.id === user.id);
    if (idx !== -1) {
      users[idx] = { ...users[idx], lastLoginAt };
      writeUsers(users);
    }
    return session;
  },
};

export const ROLE_LABELS = {
  social_worker: 'นักสังคมสงเคราะห์',
  supervisor: 'ผู้ควบคุมงาน / Supervisor',
  admin: 'ผู้ดูแลระบบ',
  researcher: 'นักวิจัย / ผู้ประเมิน',
};

export function formatRole(role) {
  return ROLE_LABELS[role] || role || 'ผู้ใช้งานทั่วไป';
}
