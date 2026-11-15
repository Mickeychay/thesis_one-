import assert from 'node:assert/strict';
import test, { beforeEach } from 'node:test';
import { authApi } from './mockAuthApi.js';

let storage;
beforeEach(() => {
  storage = new Map();
  globalThis.window = {
    localStorage: {
      getItem: (key) => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, String(value)),
      removeItem: (key) => storage.delete(key),
    },
    setTimeout: (callback) => { queueMicrotask(callback); return 0; },
  };
});

test('remembered demonstration sessions last 30 days and expose current last-login time', async () => {
  const started = Date.now();
  const session = await authApi.login({ email: 'demo@h2l.clinic', password: 'Demo1234!', rememberDevice: true });
  const ttl = new Date(session.expiresAt).getTime() - started;
  assert.ok(ttl >= 30 * 24 * 60 * 60 * 1000 && ttl < 30 * 24 * 60 * 60 * 1000 + 1000);
  assert.ok(new Date(session.user.lastLoginAt).getTime() >= started);
  assert.equal(session.user.password, undefined);
  assert.equal((await authApi.getCurrentSession()).token, session.token);
});

test('non-remembered demonstration sessions last eight hours and logout clears the session', async () => {
  const started = Date.now();
  const session = await authApi.login({ email: 'demo@h2l.clinic', password: 'Demo1234!', rememberDevice: false });
  const ttl = new Date(session.expiresAt).getTime() - started;
  assert.ok(ttl >= 8 * 60 * 60 * 1000 && ttl < 8 * 60 * 60 * 1000 + 1000);
  await authApi.logout();
  assert.equal(await authApi.getCurrentSession(), null);
});

test('demonstration recovery does not claim to send real email', async () => {
  const result = await authApi.forgotPassword({ email: 'demo@h2l.clinic' });
  assert.match(result.hint, /ไม่มีการส่งอีเมล/);
});

test('OTP demonstration login requires the generated code before a session exists', async () => {
  const result = await authApi.login({ email: 'supervisor@h2l.clinic', password: 'Super1234!', rememberDevice: false });
  assert.equal(result.status, '2fa_required');
  assert.equal(await authApi.getCurrentSession(), null);
  const record = JSON.parse(storage.get('h2l.mockAuth.otp.v1'));
  await assert.rejects(authApi.loginWithOtp({ userId: result.pendingUser.id, code: 'wrong' }), /รหัส OTP ไม่ถูกต้อง/);
  const session = await authApi.loginWithOtp({ userId: result.pendingUser.id, code: record.code, rememberDevice: false });
  assert.equal(session.user.id, result.pendingUser.id);
  assert.equal(storage.has('h2l.mockAuth.otp.v1'), false);
});
