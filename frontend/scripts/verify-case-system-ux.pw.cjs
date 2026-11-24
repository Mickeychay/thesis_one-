// Run with playwright-cli run-code --filename=frontend/scripts/verify-case-system-ux.pw.cjs
// Requires a signed-in local demonstration browser; all case results come from the API.
async (page) => {
  const checks = [];
  const check = (condition, label) => { if (!condition) throw new Error(label); checks.push(label); };
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto('http://127.0.0.1:8000/#/analysis');
  await page.reload();
  await page.addStyleTag({ content: 'html { scroll-behavior: auto !important; }' });
  await page.getByRole('button', { name: 'โหลดเคสตัวอย่าง' }).click();
  await page.locator('summary').filter({ hasText: 'การตั้งค่าการวิเคราะห์ขั้นสูง' }).click();
  const l2 = page.getByRole('checkbox', { name: 'เปิดการตรวจสอบเชิงความหมาย L2' });
  if (await l2.isChecked()) await l2.locator('xpath=ancestor::label').click();
  await page.getByRole('button', { name: /^BM25 ค้นจาก/ }).click();
  const pending = page.waitForResponse(r => r.url().endsWith('/analyze') && r.request().method() === 'POST');
  await page.getByRole('button', { name: 'วิเคราะห์เคสและค้นหาแนวทาง', exact: true }).click();
  const result = await (await pending).json();
  check(Boolean(result.case_id), 'analysis returned a real case ID');
  await page.getByRole('button', { name: /^เหตุผลของเคส/ }).click();
  await page.locator('.lex-prose').waitFor();
  const source = await page.locator('.lex-prose').textContent();
  check(source === result.case_description, 'annotated text preserves the full original case verbatim');
  for (const kind of ['target', 'agent', 'action', 'keyword', 'negation']) {
    const token = page.locator(`.lex-prose button[data-kind="${kind}"]`).first();
    if (!await token.count()) continue;
    await token.hover();
    const word = await token.innerText();
    check((await page.locator('.lex-inspector h3').innerText()).includes(word), `${kind} hover updates the linked inspector`);
    check(await token.getAttribute('aria-pressed') === 'true', `${kind} selection is visible in the source`);
    if (['agent', 'target', 'action'].includes(kind)) check(await page.locator(`.lex-relationship [data-kind="${kind}"]`).getAttribute('data-active') === 'true', `${kind} role is emphasized in the relationship`);
  }
  for (let index = 0; index < result.sentence_profile.events.length; index++) {
    const event = result.sentence_profile.events[index];
    await page.locator('.lex-events > button').nth(index).click();
    const expected = [event.agents, event.actions, event.targets].map(v => v.join(', ') || 'ยังไม่ระบุ');
    check(JSON.stringify(await page.locator('.lex-relationship strong').allTextContents()) === JSON.stringify(expected), `event ${index + 1} uses the exact event roles from the API`);
  }
  await page.locator('.lex-keywords button').filter({ hasText: /^เครียด$/ }).click();
  check((await page.locator('.lex-inspector h3').innerText()).includes('เครียด'), 'overlapped short keyword remains inspectable');
  await page.locator('.lex-prose button[data-kind="target"]').first().focus();
  check((await page.locator('.lex-inspector .lex-type').innerText()).includes('ผู้รับผล'), 'keyboard focus updates the role inspector');
  await page.mouse.move(5, 5);
  await page.locator('.lex-reader').screenshot({ path: 'output/playwright/lexical-linked-desktop.png', animations: 'disabled', style: '.workspace-topbar,.workspace-skip { visibility: hidden !important; }' });
  for (const width of [320, 390, 768]) {
    await page.setViewportSize({ width, height: 900 });
    await page.waitForFunction(() => document.documentElement.scrollWidth <= innerWidth);
    check(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `lexical page has no overflow at ${width}`);
  }
  await page.setViewportSize({ width: 390, height: 900 });
  await page.locator('.lex-reader').screenshot({ path: 'output/playwright/lexical-linked-mobile.png', animations: 'disabled', style: '.workspace-topbar,.workspace-skip { visibility: hidden !important; }' });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.getByRole('button', { name: /^กราฟและรายละเอียดเคส/ }).click();
  await page.locator('.ve-case-view').waitFor();
  check((await page.locator('.ve-source-line').innerText()).includes(result.case_id), 'case explorer retains the current case');
  check(await page.locator('.ea-atlas').count() === 0, 'case explorer contains no system benchmark');
  await page.locator('.ve-case-view .ve-table-action').first().click();
  check(await page.locator('.ve-case-inspection').count() === 1, 'case table opens the selected document and score');
  check(!/<table|<tr|<td|<th/i.test(await page.locator('.ve-case-inspection details p').innerText()), 'document details show readable text without exported HTML tags');
  await page.locator('.ve-case-view').screenshot({ path: 'output/playwright/case-detail-linked.png', animations: 'disabled', style: '.workspace-topbar,.workspace-skip { visibility: hidden !important; }' });
  await page.getByRole('button', { name: /^ภาพรวมผลของระบบ/ }).click();
  await page.locator('.ea-atlas').waitFor();
  check(await page.locator('.ve-case-view').count() === 0, 'system explorer contains no current-case result');
  check(await page.locator('.ve-scope').count() === 0, 'system and case scopes are separate routes');
  const api = await (await page.request.get('http://127.0.0.1:8000/evaluation/artifacts')).json();
  const data = api.data;
  const names = { 'BM25': 'bm25_only', 'H2L · BM25': 'h2l-bm25', 'Dense': 'naive_rag', 'H2L · Dense': 'h2l-naive_rag', 'HyDE': 'hyde', 'H2L · HyDE': 'h2l-hyde', 'Hybrid': 'basic', 'H2L · Hybrid': 'h2l-hybrid', 'QE · BM25': 'expand-bm25', 'QE · Dense': 'expand-naive_rag', 'QE · HyDE': 'expand-hyde', 'QE · Hybrid': 'expand-hybrid' };
  for (let view = 0; view < 4; view++) {
    await page.locator('.ea-view-tabs button').nth(view).click();
    const svg = page.locator('.ea-svg');
    await svg.scrollIntoViewIfNeeded();
    await page.waitForFunction(() => { const rect = document.querySelector('.ea-svg')?.getBoundingClientRect(); return rect && rect.bottom > 150 && rect.top < innerHeight; });
    const box = await svg.boundingBox();
    const pointerY = ratio => Math.max(150, Math.min(850, box.y + box.height * ratio));
    await page.mouse.move(box.x + box.width * .4, pointerY(.45));
    await page.locator('.ea-inspection-tooltip').waitFor();
    const before = await page.locator('.ea-inspection-tooltip').innerText();
    check(before.includes('ค่าจุดข้อมูลจริง'), `view ${view + 1}: hover shows the exact point value`);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * .18, pointerY(.85), { steps: 8 });
    const during = await page.locator('.ea-inspection-tooltip').innerText();
    check(during !== before, `view ${view + 1}: dragging changes the inspected measurement`);
    await page.mouse.up();
    check((await page.locator('.ea-inspection-tooltip').innerText()).includes('ปักหมุด'), `view ${view + 1}: releasing drag pins the value`);
    const pinned = await page.locator('.ea-inspection-tooltip').innerText();
    await page.mouse.move(10, 10);
    check(await page.locator('.ea-inspection-tooltip').innerText() === pinned, `view ${view + 1}: pinned value persists after pointer leaves`);
    const value = parseFloat(await page.locator('.ea-big-number').innerText());
    const system = names[(await page.locator('.ea-reading-name').innerText()).trim()];
    const metric = (await page.locator('.ea-reading > h3').innerText()).trim();
    if (view === 2) {
      const sample = await page.locator('.ea-sample-size').innerText();
      check(sample.includes('ค่ารายเคส'), 'distribution inspector distinguishes case value from system mean');
      const id = sample.replace(/^ค่ารายเคส (.+) ·.*$/, '$1');
      const observations = data.per_strategy[system].filter(row => row.case_id === id).map(row => row.metrics[metric]).filter(value => typeof value === 'number');
      const expected = observations.reduce((a, b) => a + b, 0) / observations.length;
      check(Math.abs(value - expected) < .000051, 'distribution point matches the recorded case observations');
    } else {
      check(Boolean(system && data.aggregates[system]?.[metric]), `view ${view + 1}: inspected series has an evaluation artifact`);
      check(Math.abs(value - data.aggregates[system][metric].mean) < .000051, `view ${view + 1}: reading matches the actual evaluation API`);
    }
    check(await page.locator('.ea-inspect-marker').count() === 1, `view ${view + 1}: plotted marker tracks the read value`);
    await page.getByRole('button', { name: /เลิกปักหมุด/ }).click();
    check(await page.locator('.ea-inspection-tooltip').count() === 0, `view ${view + 1}: unpin restores exploration`);
  }
  await page.locator('.ea-view-tabs button').first().click();
  await page.locator('.ea-atlas').screenshot({ path: 'output/playwright/system-atlas-interactive.png', animations: 'disabled', style: '.workspace-topbar,.workspace-skip { visibility: hidden !important; }' });
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.waitForFunction(() => document.documentElement.scrollWidth <= innerWidth);
    check(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `system page has no overflow at ${width}`);
  }
  await page.setViewportSize({ width: 390, height: 900 });
  await page.locator('.ea-atlas').screenshot({ path: 'output/playwright/system-atlas-mobile.png', animations: 'disabled', style: '.workspace-topbar,.workspace-skip { visibility: hidden !important; }' });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.getByRole('button', { name: 'Metric Explorer', exact: true }).click();
  await page.getByRole('button', { name: /Heatmap/ }).click();
  await page.locator('.ve-heat-cell').first().hover();
  const caseId = await page.locator('.ve-heatmap tbody th').first().innerText();
  check((await page.locator('.ve-reading-system').innerText()).includes(caseId), 'heatmap hover updates the sample reading');
  await page.getByRole('button', { name: /Comparison เปรียบเทียบ/ }).click();
  const bar = page.locator('.ve-chart .recharts-bar-rectangle path').first();
  await bar.hover();
  check((await page.locator('.ve-reading .ve-eyebrow').innerText()).includes('LIVE'), 'comparison chart hover updates the live reading');
  await page.getByRole('button', { name: /Quality × Latency/ }).click();
  await page.locator('.recharts-scatter-symbol').last().hover();
  check((await page.locator('.ve-reading .ve-eyebrow').innerText()).includes('LIVE'), 'latency scatter hover updates the live reading');
  await page.getByRole('button', { name: /Radar ภาพรวม/ }).click();
  await page.locator('.recharts-radar-dot').first().hover();
  check((await page.locator('.ve-reading .ve-eyebrow').innerText()).includes('LIVE'), 'radar hover updates the live reading');
  await page.getByRole('button', { name: /^หลักฐานงานวิจัย/ }).click();
  await page.getByRole('heading', { name: 'หลักฐานงานวิจัยของระบบ' }).waitFor();
  check(await page.getByRole('button', { name: /ผลประเมินเคสปัจจุบัน/ }).count() === 0, 'research menu does not mix in a case-level scope switch');
  await page.getByRole('button', { name: /^ทบทวนเคส/ }).click();
  const input = page.getByRole('textbox', { name: 'รายละเอียดสถานการณ์และบริบทสุขภาพ *' });
  await input.fill('ผู้ป่วยหญิงอายุ 35 ปี รู้สึกเครียดและรายได้น้อย ต้องการคำปรึกษาเรื่องค่าใช้จ่ายในการรักษา');
  await page.getByRole('button', { name: /^เหตุผลของเคส/ }).click();
  check(await page.locator('.lex-reader').count() === 0, 'changing the case hides stale language results');
  await page.getByRole('button', { name: /^ทบทวนเคส/ }).click();
  const next = page.waitForResponse(r => r.url().endsWith('/analyze') && r.request().method() === 'POST');
  await page.getByRole('button', { name: 'วิเคราะห์เคสที่แก้ไขแล้ว', exact: true }).click();
  const unresolved = await (await next).json();
  await page.getByRole('button', { name: /^เหตุผลของเคส/ }).click();
  await page.locator('.lex-reader').waitFor();
  check(unresolved.sentence_profile.events.length === 0, 'unresolved case has no fabricated event');
  const mention = page.locator('.lex-prose [data-kind="mention"]').first();
  check(await mention.count() > 0, 'unresolved case shows a neutral person mention');
  await mention.click();
  check((await page.locator('.lex-inspector .lex-type').innerText()).includes('ยังไม่ยืนยันบทบาท'), 'possible person role is explicitly unconfirmed');
  check((await page.locator('.lex-relationship strong').allTextContents()).every(value => value === 'ยังไม่ระบุ'), 'unresolved case does not display inferred agent/target/action');
  await page.setViewportSize({ width: 390, height: 900 });
  await page.getByRole('button', { name: 'เปลี่ยนเป็นโหมดมืด' }).click();
  await page.locator('.lex-reader').screenshot({ path: 'output/playwright/lexical-unresolved-dark.png', animations: 'disabled', style: '.workspace-topbar,.workspace-skip { visibility: hidden !important; }' });
  await page.getByRole('button', { name: 'เปลี่ยนเป็นโหมดสว่าง' }).click();
  await page.setViewportSize({ width: 1440, height: 1000 });
  check(errors.length === 0, `no browser runtime errors: ${errors.join('; ')}`);
  return { checks: checks.length, passed: checks, localCaseId: result.case_id, errors };
}
