// Run after signing in to the local app:
// playwright-cli run-code --filename=frontend/scripts/verify-visualizations.pw.cjs
// Reads the real local API; aborts one request to exercise error recovery.
async (page) => {
  const check = (condition, message) => { if (!condition) throw new Error(message); };
  const response = await page.request.get('http://127.0.0.1:8000/evaluation/artifacts');
  check(response.ok(), 'Evaluation API must be running');
  const { data } = await response.json();
  const browserErrors = [];
  const recordError = (error) => browserErrors.push(error.message);
  page.on('pageerror', recordError);
  const root = new URL(page.url()).origin;
  const formatted = (value) => new Intl.NumberFormat('th-TH', { maximumFractionDigits: 4 }).format(value);
  const close = (display, expected) => Math.abs(parseFloat(display.replaceAll(',', '')) - expected) <= 0.000051;
  const reading = () => page.locator('.ve-main-value').innerText();
  await page.goto(`${root}/#/visualizations`);
  await page.locator('.ve-metric-field select').waitFor();
  const controls = page.locator('.ve-controls select');
  await controls.nth(1).selectOption('h2l-hybrid');
  await controls.nth(2).selectOption('basic');
  await controls.nth(0).selectOption('nDCG@5');
  check(close(await reading(), data.aggregates['h2l-hybrid']['nDCG@5'].mean), 'Selected nDCG@5 must match API');
  check(await page.locator('.ve-radar .recharts-polar-angle-axis').textContent().then(text => text.includes('nDCG@5') && !text.includes('nDCG@10')), 'Radar must follow the selected K');

  await page.getByRole('button', { name: /Heatmap/ }).click();
  const cells = await page.locator('.ve-heatmap tbody tr').evaluateAll(rows => rows.map(row => ({
    id: row.querySelector('th').textContent,
    values: [...row.querySelectorAll('button')].map(button => button.textContent),
  })));
  for (const row of cells) {
    for (const [index, system] of ['h2l-hybrid', 'basic'].entries()) {
      const observations = data.per_strategy[system].filter(item => item.case_id === row.id).map(item => item.metrics['nDCG@5']).filter(value => typeof value === 'number');
      const expected = observations.length ? formatted(observations.reduce((sum, value) => sum + value, 0) / observations.length) : '—';
      check(row.values[index] === expected, `Heatmap ${row.id}/${system} must match recorded scores`);
    }
  }
  await page.locator('.ve-heatmap tbody button').first().click();
  check((await page.locator('.ve-reading-system').innerText()).includes(cells[0].id), 'Heatmap click must read the selected case');
  check(close(await reading(), parseFloat(cells[0].values[0])), 'Selected case reading must match its cell');
  await page.screenshot({ path: 'output/playwright/visualize-heatmap.png', fullPage: true });

  await page.getByRole('button', { name: /^เปรียบเทียบ/ }).click();
  await controls.nth(0).selectOption('MAP');
  for (const [system, metrics] of Object.entries(data.aggregates)) {
    const row = page.locator('.ve-table tbody tr').filter({ has: page.getByRole('button', { name: system, exact: true }) });
    check(close(await row.locator('td').first().innerText(), metrics.MAP.mean), `MAP ${system} must match API`);
  }
  await controls.nth(3).selectOption('percent');
  check(close(await reading(), data.aggregates['h2l-hybrid'].MAP.mean * 100), 'Percent conversion must be raw × 100');
  await page.getByRole('button', { name: /คุณภาพ × เวลา/ }).click();
  check(await page.locator('.recharts-scatter-symbol').count() === Object.keys(data.aggregates).length, 'Scatter must show recorded score/time pairs');

  const responsive = [];
  await page.emulateMedia({ reducedMotion: 'reduce' });
  for (const width of [320, 375, 414, 768, 1200]) {
    await page.setViewportSize({ width, height: 900 });
    for (const name of [/Radar/, /Heatmap/, /^เปรียบเทียบ/, /คุณภาพ × เวลา/]) {
      await page.getByRole('button', { name }).click();
      const dimensions = await page.evaluate(() => ({ viewport: innerWidth, content: document.documentElement.scrollWidth }));
      check(dimensions.content <= dimensions.viewport, `No horizontal page overflow at ${width}px in ${name}`);
    }
    responsive.push(width);
    if (width === 375) await page.screenshot({ path: 'output/playwright/visualize-mobile.png', fullPage: true });
  }
  await page.evaluate(() => document.documentElement.classList.add('dark'));
  await page.getByRole('button', { name: /Heatmap/ }).click();
  await page.screenshot({ path: 'output/playwright/visualize-dark.png', fullPage: true });
  await page.evaluate(() => document.documentElement.classList.remove('dark'));

  await page.getByRole('button', { name: /ผลเคสปัจจุบัน/ }).click();
  check(await page.getByRole('heading', { name: 'ยังไม่มีผลการประเมินเคสปัจจุบัน' }).isVisible(), 'No invented current-case results after reload');
  await page.getByRole('link', { name: /ไปที่หน้าประเมินเคส/ }).click();
  check(new URL(page.url()).hash === '#/analysis', 'Case link should navigate');
  await page.goBack();
  await page.getByRole('heading', { name: 'ภาพรวมผลการประเมิน' }).waitFor();
  await page.getByRole('button', { name: /ผลการทดสอบระบบ/ }).click();
  const apiPattern = '**/evaluation/artifacts';
  await page.route(apiPattern, route => route.abort());
  await page.reload();
  await page.getByRole('heading', { name: 'ยังโหลดผลการประเมินไม่ได้' }).waitFor();
  check(await page.locator('.recharts-wrapper').count() === 0, 'API failure must not show sample charts');
  await page.unroute(apiPattern);
  await page.getByRole('button', { name: 'ลองโหลดใหม่' }).click();
  await page.locator('.ve-metric-field select').waitFor();
  await page.getByRole('button', { name: /Radar/ }).click();
  await page.locator('.ve-controls select').nth(3).selectOption('raw');
  await page.locator('.ve-metric-field select').selectOption('nDCG@10');
  await page.screenshot({ path: 'output/playwright/visualize-desktop.png', fullPage: true });
  page.off('pageerror', recordError);
  check(browserErrors.length === 0, browserErrors.join('\n'));
  return { matchedVisibleHeatmapCells: cells.length * 2, systems: Object.keys(data.aggregates).length, responsiveWidths: responsive, apiFailureRecovery: true, navigation: true, browserErrors };
}
