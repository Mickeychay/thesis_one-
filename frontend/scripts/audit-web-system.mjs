import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const base = process.env.H2L_DASHBOARD_URL || 'http://127.0.0.1:8000/';
const cdpBase = process.env.CHROME_CDP_URL || 'http://127.0.0.1:9223';
const output = path.resolve(process.cwd(), '../output/playwright');
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const checks = [];
const browserErrors = [];
const pending = new Map();
let requestId = 0;
let socket;

function send(method, params = {}) {
  const id = ++requestId;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`${method} timed out`)); }, 20000);
    pending.set(id, { resolve: (value) => { clearTimeout(timer); resolve(value); }, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expression) {
  const result = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  return result.result?.value;
}
async function waitFor(expression, timeout = 30000) {
  const started = Date.now();
  while (Date.now() - started < timeout) { if (await evaluate(expression)) return; await pause(80); }
  throw new Error(`Condition timed out: ${expression}`);
}
function check(name, success, details = null, fatal = true) {
  checks.push({ name, status: success ? 'passed' : 'failed', details });
  if (!success && fatal) throw new Error(`${name}: ${JSON.stringify(details)}`);
}
async function screenshot(name) {
  await pause(300);
  const capture = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  await writeFile(path.join(output, `${name}.png`), Buffer.from(capture.data, 'base64'));
}
async function viewport(width, height = 1000) {
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 768 });
  await pause(140);
}
async function clickText(text, exact = false, scope = 'document') {
  return evaluate(`(() => {
    const visible = (item) => { const r = item.getBoundingClientRect(); const style = getComputedStyle(item); return r.width > 0 && r.height > 0 && style.visibility !== 'hidden' && style.display !== 'none'; };
    const target = [...${scope}.querySelectorAll('button')].find((item) => visible(item) && ${exact ? 'item.textContent.trim() ===' : 'item.textContent.includes('} ${JSON.stringify(text)} ${exact ? '' : ')'});
    if (!target || target.disabled) throw new Error('Enabled button not found: ' + ${JSON.stringify(text)});
    target.click(); return true;
  })()`);
}
async function setInput(id, value) {
  await evaluate(`(() => { const input = document.getElementById(${JSON.stringify(id)}); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(input, ${JSON.stringify(value)}); input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true })); })()`);
  await pause(30);
}
async function clickSelector(selector) {
  return evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);
}

try {
  await mkdir(output, { recursive: true });
  const response = await fetch(`${cdpBase}/json/new?about:blank`, { method: 'PUT' });
  if (!response.ok) throw new Error(`Cannot create isolated audit tab: ${response.status}`);
  const target = await response.json();
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.addEventListener('open', resolve, { once: true }); socket.addEventListener('error', reject, { once: true }); });
  socket.addEventListener('message', (event) => {
    const message = JSON.parse(event.data);
    if (message.id && pending.has(message.id)) {
      const task = pending.get(message.id); pending.delete(message.id);
      if (message.error) task.reject(new Error(message.error.message)); else task.resolve(message.result);
    }
    if (message.method === 'Runtime.exceptionThrown') browserErrors.push(message.params.exceptionDetails?.exception?.description || message.params.exceptionDetails?.text);
    if (message.method === 'Runtime.consoleAPICalled' && message.params.type === 'error') browserErrors.push(message.params.args.map((arg) => arg.value || arg.description).join(' '));
  });
  await send('Runtime.enable'); await send('Page.enable');
  await viewport(1440);
  await send('Page.navigate', { url: base });
  await waitFor('Boolean(document.querySelector("#login-email") || document.querySelector("#case-description"))');
  await evaluate(`localStorage.removeItem('h2l.mockAuth.session.v1')`);
  await send('Page.reload');
  await waitFor('Boolean(document.querySelector("#login-email"))');
  await evaluate('document.fonts.ready');
  check('Explicit local demonstration notice', await evaluate('document.body.innerText.includes("บัญชีสาธิตในเบราว์เซอร์")'));
  await screenshot('auth-desktop-after');
  await viewport(390, 844);
  const mobile = await evaluate('({width: innerWidth, scroll: document.documentElement.scrollWidth})');
  check('Login mobile width', mobile.scroll <= mobile.width + 1, mobile);
  await screenshot('auth-mobile-after');
  await viewport(1440);
  await clickSelector('a[href="/terms"]');
  await waitFor('Boolean(document.querySelector("[role=dialog]"))');
  check('Terms link opens a useful dialog', await evaluate('document.querySelector("[role=dialog]").innerText.includes("ระบบสาธิต")'));
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape' });
  await waitFor('!document.querySelector("[role=dialog]")');
  await setInput('login-password', 'Demo1234!');
  await clickSelector('button[aria-label="แสดงรหัสผ่าน"]');
  await pause(40);
  check('Login password reveal', await evaluate('document.querySelector("#login-password").type === "text"'));
  await clickSelector('button[aria-label="ซ่อนรหัสผ่าน"]');
  await pause(40);
  check('Login password hide', await evaluate('document.querySelector("#login-password").type === "password"'));
  await clickText('สมัครสมาชิก', true);
  await waitFor('Boolean(document.querySelector("#reg-password"))');
  await setInput('reg-password', 'Demo1234!');
  await clickSelector('button[aria-label="แสดงรหัสผ่าน"]');
  await pause(40);
  check('Registration password reveal', await evaluate('document.querySelector("#reg-password").type === "text"'));
  await clickText('เข้าสู่ระบบ', true);
  await waitFor('Boolean(document.querySelector("#login-email"))');
  await setInput('login-email', 'demo@h2l.clinic');
  await setInput('login-password', 'Demo1234!');
  await evaluate('document.querySelector("#login-email").closest("form").requestSubmit()');
  await waitFor('Boolean(document.querySelector("#case-description"))');
  check('Fresh local demonstration sign-in reaches workspace', true);
  await clickText('โหลดเคสตัวอย่าง', true);
  await evaluate(`(() => { const summary = [...document.querySelectorAll('summary')].find((item) => item.textContent.includes('การตั้งค่าการวิเคราะห์ขั้นสูง')); if (!summary.closest('details').open) summary.click(); })()`);
  await waitFor('Boolean(document.querySelector("#l2-model-select")?.options.length > 1)');
  const families = [
    { label: 'BM25', baseline: 'bm25_only', enhanced: 'h2l-bm25' },
    { label: 'Dense / Naive RAG', baseline: 'naive_rag', enhanced: 'h2l-naive_rag' },
    { label: 'HyDE', baseline: 'hyde', enhanced: 'h2l-hyde' },
    { label: 'Hybrid', baseline: 'basic', enhanced: 'h2l-hybrid' },
  ];
  const selectionMatrix = [];
  for (const family of families) {
    await waitFor(`(() => { const group = [...document.querySelectorAll('fieldset')].find((item) => item.textContent.includes('วิธีค้นคืนข้อมูล')); const button = [...(group?.querySelectorAll('button') || [])].find((item) => item.querySelector('span')?.textContent === ${JSON.stringify(family.label)}); return Boolean(button && !button.disabled); })()`, 180000);
    await evaluate(`(() => { const group = [...document.querySelectorAll('fieldset')].find((item) => item.textContent.includes('วิธีค้นคืนข้อมูล')); const button = [...group.querySelectorAll('button')].find((item) => item.querySelector('span')?.textContent === ${JSON.stringify(family.label)}); button.click(); })()`);
    await pause(40);
    for (const mode of ['baseline', 'enhanced']) {
      const label = mode === 'baseline' ? 'Baseline (ไม่มี H2L)' : 'H2L Enhanced';
      await clickText(label);
      await pause(40);
      const l2 = await evaluate(`(() => { const control = document.querySelector('input[aria-label="เปิดการตรวจสอบเชิงความหมาย L2"]'); return {checked:control.checked, disabled:control.disabled}; })()`);
      check(`${family[mode]} L2 control policy`, mode === 'baseline' ? !l2.checked && l2.disabled : l2.checked && !l2.disabled, l2);
      for (const topK of [5, 10, 15, 20]) {
        await clickText(`Top ${topK}`, true);
        await pause(30);
        const selected = await evaluate(`(() => { const button = [...document.querySelectorAll('button')].find((item) => item.textContent.trim() === 'Top ${topK}'); return button?.getAttribute('aria-pressed') === 'true'; })()`);
        check(`${family[mode]} Top ${topK} selection`, selected);
        selectionMatrix.push({ strategy: family[mode], topK, status: 'ui-selection-passed', submitted: false });
      }
    }
  }
  await clickText('Top 15', true);
  await screenshot('strategy-controls-after');
  const workspaceLabels = { keywords: 'เหตุผลของระบบ', pipeline: 'เหตุผลของระบบ', vectors: 'เหตุผลของระบบ', evaluation: 'หลักฐานงานวิจัย', visualizations: 'Visualize', analysis: 'ทบทวนเคส' };
  for (const route of ['keywords', 'pipeline', 'vectors', 'evaluation', 'visualizations', 'analysis']) {
    await evaluate(`location.hash = '#/${route}'`);
    await waitFor(`location.hash === '#/${route}' && Boolean(document.querySelector('#main-content'))`);
    await pause(180);
    const navigationState = await evaluate(`({active: [...document.querySelectorAll('button[aria-current="page"]')].map((item) => item.textContent).join(' '), heading: document.querySelector('#main-content h1')?.textContent || ''})`);
    check(`Workspace navigation ${route}`, navigationState.active.includes(workspaceLabels[route]), navigationState);
  }
  const responsiveMatrix = [];
  for (const width of [320, 390, 768, 1440]) {
    await viewport(width, width < 768 ? 844 : 1000);
    for (const route of ['analysis', 'keywords', 'pipeline', 'vectors', 'evaluation', 'visualizations']) {
      await evaluate(`location.hash = '#/${route}'`);
      await waitFor(`Boolean(document.querySelector('.h2l-shell[data-workspace="${['keywords', 'pipeline', 'vectors'].includes(route) ? 'explainability' : route}"]'))`);
      await pause(350);
      if (route === 'visualizations') await waitFor('!document.querySelector(".ve-loading")', 45000);
      const layout = await evaluate(`({width: innerWidth, documentWidth: document.documentElement.scrollWidth, bodyWidth: document.body.scrollWidth, exceptions: ${browserErrors.length}})`);
      const success = layout.documentWidth <= width + 1 && layout.bodyWidth <= width + 1 && browserErrors.length === 0;
      check(`${route} responsive width ${width}`, success, layout, false);
      responsiveMatrix.push({ route, requestedWidth: width, ...layout, status: success ? 'passed' : 'failed' });
    }
  }
  await evaluate(`location.hash = '#/keywords'`);
  await waitFor('Boolean(document.querySelector("#explain-tab-keywords"))');
  await evaluate('document.querySelector("#explain-tab-keywords").focus()');
  for (const [key, expected] of [['ArrowRight', 'pipeline'], ['ArrowRight', 'vectors'], ['Home', 'keywords'], ['End', 'vectors'], ['ArrowRight', 'keywords'], ['ArrowLeft', 'vectors']]) {
    await send('Input.dispatchKeyEvent', { type: 'keyDown', key, code: key });
    await waitFor(`location.hash === '#/${expected}' && document.activeElement?.id === 'explain-tab-${expected}' && document.querySelector('#explain-tab-${expected}')?.getAttribute('aria-selected') === 'true'`);
    check(`Explainability keyboard ${key} → ${expected}`, true);
  }
  await evaluate(`location.hash = '#/analysis'`);
  await waitFor('Boolean(document.querySelector("#case-description"))');
  await viewport(390, 844);
  await clickSelector('button[aria-label="เปิดเมนูหลัก"]');
  await waitFor(`Boolean(document.querySelector('button[aria-label="ปิดเมนู"]'))`);
  const drawer = await evaluate(`(() => { const button = document.querySelector('button[aria-label="ปิดเมนู"]'); const bounds = button.closest('aside').getBoundingClientRect(); return {left:bounds.left,width:bounds.width,viewport:innerWidth}; })()`);
  check('Mobile navigation drawer fits viewport', drawer.left >= 0 && drawer.width <= drawer.viewport, drawer);
  check('Mobile drawer receives focus', await evaluate(`document.activeElement === document.querySelector('button[aria-label="ปิดเมนู"]')`));
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9, modifiers: 8 });
  check('Mobile drawer traps reverse Tab', await evaluate(`(() => { const controls = [...document.querySelector('.workspace-drawer').querySelectorAll('button:not([disabled]), a[href], [tabindex="0"]')]; return document.activeElement === controls[controls.length - 1]; })()`));
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9, modifiers: 0 });
  check('Mobile drawer traps forward Tab', await evaluate(`document.activeElement === document.querySelector('button[aria-label="ปิดเมนู"]')`));
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape' });
  await waitFor(`!document.querySelector('.workspace-mobile-dialog') && document.activeElement === document.querySelector('button[aria-label="เปิดเมนูหลัก"]')`);
  check('Mobile drawer Escape closes and restores focus', true);
  await screenshot('workspace-mobile-after');
  check('No uncaught browser exceptions', browserErrors.length === 0, browserErrors);
  const report = { timestamp: new Date().toISOString(), dashboardUrl: base, status: checks.every((item) => item.status === 'passed') ? 'passed' : 'failed', checks, selectionMatrix, responsiveMatrix, limitations: ['The 32 strategy/Top-K combinations are UI selection checks; they do not represent 32 live retrieval/model executions.', 'Authentication, OTP, recovery and SSO remain explicitly local demonstrations.', 'No real case or external user information is used.'] };
  await writeFile(path.join(output, 'web-system-audit.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ status: report.status, dashboardUrl: base, passedChecks: checks.filter((item) => item.status === 'passed').length, totalChecks: checks.length, failedChecks: checks.filter((item) => item.status === 'failed'), selectionCombinations: selectionMatrix.length, responsiveCombinations: responsiveMatrix.length, browserErrors: browserErrors.length, report: path.join(output, 'web-system-audit.json'), limitations: report.limitations }, null, 2));
  if (report.status === 'failed') process.exitCode = 1;
} catch (error) {
  const report = { timestamp: new Date().toISOString(), dashboardUrl: base, status: 'failed', error: error.message, checks, browserErrors };
  await mkdir(output, { recursive: true });
  await writeFile(path.join(output, 'web-system-audit.json'), JSON.stringify(report, null, 2));
  console.error(JSON.stringify(report, null, 2)); process.exitCode = 1;
} finally { socket?.close(); }
