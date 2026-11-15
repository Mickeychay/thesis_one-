import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const base = process.env.H2L_DASHBOARD_URL || 'http://127.0.0.1:8000/';
const cdp = process.env.CHROME_CDP_URL || 'http://127.0.0.1:9223';
const output = path.resolve(process.cwd(), '../output/playwright');
const checks = [];
const errors = [];
const requests = [];
const pending = new Map();
let nextId = 0;
let socket;
let previousUsers;
const stamp = Date.now();
const email = `qa-auth-${stamp}@example.test`;
const initialPassword = 'QaLocalOnly123!';
const changedPassword = 'QaChangedOnly456!';
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function send(method, params = {}) {
  const id = ++nextId;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`${method} timed out`)); }, 20000);
    pending.set(id, { resolve: (result) => { clearTimeout(timer); resolve(result); }, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expression) {
  const result = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  return result.result?.value;
}
async function waitFor(expression, timeout = 15000) {
  const started = Date.now();
  while (Date.now() - started < timeout) { if (await evaluate(expression)) return; await pause(70); }
  throw new Error(`Timed out: ${expression}`);
}
function check(name, success, details = null) {
  checks.push({ name, status: success ? 'passed' : 'failed', details });
  if (!success) throw new Error(`${name}: ${JSON.stringify(details)}`);
}
async function click(text) {
  await evaluate(`(() => {
    const label = ${JSON.stringify(text)};
    const button = [...document.querySelectorAll('button')].find((item) => {
      const clone = item.cloneNode(true); clone.querySelectorAll('[aria-hidden="true"]').forEach((node) => node.remove());
      const rect = item.getBoundingClientRect();
      return rect.width > 0 && rect.height > 0 && clone.textContent.replace(/\\s+/g, ' ').trim() === label;
    });
    if (!button || button.disabled) throw new Error('Button unavailable: ' + label);
    button.scrollIntoView({block:'center'}); button.click();
  })()`);
}
async function fill(selector, value) {
  await evaluate(`(() => {
    const input = document.querySelector(${JSON.stringify(selector)});
    if (!input) throw new Error('Input unavailable: ' + ${JSON.stringify(selector)});
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(input, ${JSON.stringify(value)});
    input.dispatchEvent(new Event('input', {bubbles:true})); input.dispatchEvent(new Event('change', {bubbles:true}));
  })()`);
}
async function submit() { await evaluate(`document.querySelector('form').requestSubmit()`); }
async function appReady() { await waitFor(`Boolean(document.querySelector('#case-description'))`); }
async function login(userEmail, password) {
  await waitFor(`Boolean(document.querySelector('#login-email'))`);
  await fill('#login-email', userEmail); await fill('#login-password', password); await submit();
}
async function logout() {
  await evaluate(`document.querySelector('button[aria-label^="เมนูผู้ใช้งาน:"]').click()`);
  await click('ออกจากระบบ');
  await waitFor(`Boolean(document.querySelector('#login-email'))`);
  check('Logout clears browser session', await evaluate(`!localStorage.getItem('h2l.mockAuth.session.v1')`));
}
async function mobileFit(name, screenshotName) {
  await send('Emulation.setDeviceMetricsOverride', { width:320, height:844, deviceScaleFactor:1, mobile:true });
  await pause(200);
  const layout = await evaluate(`({viewport:innerWidth, documentWidth:document.documentElement.scrollWidth, bodyWidth:document.body.scrollWidth})`);
  check(`${name} fits 320px`, layout.documentWidth <= 321 && layout.bodyWidth <= 321, layout);
  if (screenshotName) {
    const shot = await send('Page.captureScreenshot', {format:'png',captureBeyondViewport:false});
    await writeFile(path.join(output, screenshotName), Buffer.from(shot.data,'base64'));
  }
  await send('Emulation.setDeviceMetricsOverride', {width:1440,height:1000,deviceScaleFactor:1,mobile:false});
}

try {
  await mkdir(output, {recursive:true});
  const response = await fetch(`${cdp}/json/new?${encodeURIComponent(`${base}?auth-audit=${stamp}`)}`, {method:'PUT'});
  if (!response.ok) throw new Error(`Create audit tab failed: ${response.status}`);
  const target = await response.json();
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject) => { socket.addEventListener('open',resolve,{once:true});socket.addEventListener('error',reject,{once:true}); });
  socket.addEventListener('message', (event) => {
    const message = JSON.parse(event.data);
    if (pending.has(message.id)) { const item = pending.get(message.id); pending.delete(message.id); if(message.error)item.reject(new Error(message.error.message));else item.resolve(message.result); }
    if (message.method === 'Runtime.exceptionThrown') errors.push(message.params.exceptionDetails?.text || 'Browser exception');
    if (message.method === 'Network.requestWillBeSent') requests.push({method:message.params.request.method,url:message.params.request.url});
  });
  await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
  await waitFor(`Boolean(document.body)`);
  previousUsers = await evaluate(`localStorage.getItem('h2l.mockAuth.users.v1')`);
  await evaluate(`localStorage.removeItem('h2l.mockAuth.session.v1'); localStorage.removeItem('h2l.mockAuth.otp.v1')`);
  await send('Page.navigate',{url:`${base}?auth-audit=${stamp}`});
  await waitFor(`Boolean(document.querySelector('#login-email'))`);
  await click('สมัครสมาชิก');
  await waitFor(`Boolean(document.querySelector('#reg-name'))`);
  await mobileFit('Registration');
  await submit();
  await waitFor(`document.body.innerText.includes('กรุณากรอกชื่อ-นามสกุลให้ครบถ้วน')`);
  check('Registration validates empty required fields', true);
  for (const [selector,value] of Object.entries({'#reg-name':'ผู้ทดสอบ ระบบสาธิต','#reg-email':email,'#reg-org':'หน่วยงานสมมติสำหรับ QA','#reg-license':`QA-${stamp}`,'#reg-password':initialPassword,'#reg-confirm':initialPassword})) await fill(selector,value);
  await click('นักวิจัย / ผู้ประเมิน');
  await evaluate(`(() => { const boxes=[...document.querySelectorAll('input[type="checkbox"]')]; if(boxes[0].checked)boxes[0].click(); if(!boxes[1].checked)boxes[1].click(); })()`);
  await submit(); await appReady();
  check('Register dummy researcher creates local session', await evaluate(`(() => {const session=JSON.parse(localStorage.getItem('h2l.mockAuth.session.v1'));return session?.user?.email === ${JSON.stringify(email)} && session.user.role === 'researcher' && !('password' in session.user);})()`));
  await logout();
  await login(email,initialPassword); await appReady(); check('Registered account can sign in',true); await logout();
  await click('ลืมรหัสผ่าน?'); await waitFor(`Boolean(document.querySelector('#forgot-email'))`);
  await fill('#forgot-email',email); await submit();
  await waitFor(`document.body.innerText.includes('ตรวจขั้นตอนสาธิตแล้ว')`);
  check('Forgot password explicitly sends no email',await evaluate(`document.body.innerText.includes('ไม่มีการส่งอีเมล')`));
  await click('ตั้งรหัสผ่านใหม่ทันที (โหมดทดสอบ)'); await waitFor(`Boolean(document.querySelector('#reset-password'))`);
  await mobileFit('Password reset');
  await fill('#reset-password',changedPassword);await fill('#reset-confirm',changedPassword);await submit();
  await waitFor(`document.body.innerText.includes('เปลี่ยนรหัสผ่านเรียบร้อย')`);
  check('Reset password completes for local dummy account',true);
  await click('ไปหน้าเข้าสู่ระบบ'); await login(email,initialPassword);
  await waitFor(`document.body.innerText.includes('อีเมลหรือรหัสผ่านไม่ถูกต้อง')`);
  check('Previous password is rejected after reset', await evaluate(`!localStorage.getItem('h2l.mockAuth.session.v1')`));
  await login(email,changedPassword);await appReady();check('New password signs in after reset',true);await logout();
  await login('supervisor@h2l.clinic','Super1234!');
  await waitFor(`Boolean(document.querySelector('input[aria-label="หลักที่ 1"]'))`);
  check('Supervisor requires OTP before session',await evaluate(`!localStorage.getItem('h2l.mockAuth.session.v1')`));
  check('OTP resend is locked while code is valid',await evaluate(`[...document.querySelectorAll('button')].find((b)=>b.textContent.includes('สร้างรหัส OTP สาธิตใหม่'))?.disabled === true`));
  await mobileFit('OTP','auth-otp-mobile-final.png');
  for(let i=1;i<=6;i++)await fill(`input[aria-label="หลักที่ ${i}"]`,'0');
  await submit();await waitFor(`document.body.innerText.includes('รหัส OTP ไม่ถูกต้อง')`);
  check('Wrong OTP is rejected without session',await evaluate(`!localStorage.getItem('h2l.mockAuth.session.v1')`));
  const otp = await evaluate(`document.body.innerText.match(/รหัส OTP สำหรับทดสอบ: ([0-9]{6})/)?.[1]`);
  if(!otp)throw new Error('Visible demonstration OTP not found');
  for(let i=1;i<=6;i++)await fill(`input[aria-label="หลักที่ ${i}"]`,otp[i-1]);
  await submit();await appReady();
  check('Correct OTP creates supervisor session and clears code',await evaluate(`JSON.parse(localStorage.getItem('h2l.mockAuth.session.v1'))?.user?.role === 'supervisor' && !localStorage.getItem('h2l.mockAuth.otp.v1')`));await logout();
  for(const [provider,label] of [['google','ทดลอง Google Workspace (จำลอง)'],['hospital','ทดลอง SSO โรงพยาบาล (จำลอง)']]) {
    await click(label);await appReady();
    check(`${provider} simulated SSO creates matching local profile`,await evaluate(`JSON.parse(localStorage.getItem('h2l.mockAuth.session.v1'))?.user?.ssoProvider === ${JSON.stringify(provider)}`));
    await logout();
  }
  const externalMutations=requests.filter((request)=>request.method !== 'GET' && request.method !== 'OPTIONS' && new URL(request.url).origin !== new URL(base).origin);
  check('Auth flows send no mutation requests to external services',externalMutations.length === 0,externalMutations);
  check('Auth flows send no analyze requests',requests.every((request)=>!request.url.match(/\/analyze(?:\?|$)/)));
  check('No uncaught browser exceptions',errors.length===0,errors);
  const report={timestamp:new Date().toISOString(),dashboardUrl:base,status:'passed',passedChecks:checks.length,totalChecks:checks.length,checks,limitations:['All auth flows are browser-local demonstrations using synthetic data.','OTP resend cooldown was checked; five-minute expiration was not waited out.','No real OAuth, email or backend authorization was verified.']};
  await writeFile(path.join(output,'auth-flows-audit.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
} catch(error) {
  const report={timestamp:new Date().toISOString(),dashboardUrl:base,status:'failed',error:error.message,checks,errors};
  await writeFile(path.join(output,'auth-flows-audit.json'),JSON.stringify(report,null,2));console.error(JSON.stringify(report,null,2));process.exitCode=1;
} finally {
  if(socket?.readyState===WebSocket.OPEN) {
    try { await evaluate(`localStorage.removeItem('h2l.mockAuth.session.v1');localStorage.removeItem('h2l.mockAuth.otp.v1');${previousUsers === null ? "localStorage.removeItem('h2l.mockAuth.users.v1')" : previousUsers === undefined ? '' : `localStorage.setItem('h2l.mockAuth.users.v1',${JSON.stringify(previousUsers)})`}`); } catch { /* Keep original audit result if cleanup cannot reach the tab. */ }
    socket.close();
  }
}
