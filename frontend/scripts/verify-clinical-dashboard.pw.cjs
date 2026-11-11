async (page) => {
  const check = (condition, message) => { if (!condition) throw new Error(message); };
  const equal = (actual, expected, message) => check(Math.abs(actual - expected) < 1e-9, `${message}: ${actual} versus ${expected}`);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const origin = 'http://127.0.0.1:5174';
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto(`${origin}/clinical-dashboard.html`);
  await page.locator('#precision-value').waitFor();
  await page.evaluate(() => document.fonts.ready);
  const response = await page.request.get(`${origin}/clinical-dashboard-data.json`);
  check(response.ok(), 'Recorded dashboard JSON must be available');
  const data = await response.json();
  check(data.meta.schema_version === 2, 'Dashboard must use the four-pair retrieval schema');
  const systemMap = Object.fromEntries(data.systems.map(system => [system.id, system]));
  const formatNumber = value => Number.isFinite(value) ? new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 }).format(value) : '—';
  const formatFixed = (value, digits = 3) => Number.isFinite(value) ? new Intl.NumberFormat('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value) : '—';
  const formatPercent = value => Number.isFinite(value) ? `${formatNumber(value * 100)}%` : '—';
  const formatKpi = (key, value) => key === 'precision' ? formatPercent(value) : key === 'f1' ? formatFixed(value) : key === 'fp_per_tp' ? formatFixed(value, 2) : formatNumber(value);
  const rowsFor = (system, category = 'all') => system.cases.filter(row => category === 'all' || row.gold_categories.includes(category));
  const rawMetrics = rows => {
    let tp = 0, fp = 0, fn = 0;
    for (const row of rows) {
      const relevant = new Set(row.relevant_document_ids);
      const retrieved = new Set(row.retrieved_docs.map(document => document.id));
      for (const document of row.retrieved_docs) {
        check((document.grade > 0) === relevant.has(document.id), `Recorded grade/qrels mismatch: ${row.id} / ${document.id}`);
        if (relevant.has(document.id)) tp += 1;
        else fp += 1;
      }
      for (const id of relevant) if (!retrieved.has(id)) fn += 1;
    }
    return {
      tp, fp, fn,
      precision: tp + fp ? tp / (tp + fp) : null,
      recall: tp + fn ? tp / (tp + fn) : null,
      f1: 2 * tp + fp + fn ? 2 * tp / (2 * tp + fp + fn) : null,
      fp_per_tp: tp ? fp / tp : null,
      ndcg10: rows.length ? rows.reduce((sum, row) => sum + row.ndcg10, 0) / rows.length : null,
    };
  };
  const expectedMetric = (systemId, category) => rawMetrics(rowsFor(systemMap[systemId], category));
  const assertSingleKpis = async (pair, category = 'all') => {
    const before = expectedMetric(pair.before, category);
    const after = expectedMetric(pair.after, category);
    for (const key of ['precision', 'f1', 'fp', 'fp_per_tp']) {
      const actual = await page.locator(`#${key}-value`).evaluate(node => [...node.childNodes].filter(child => child.nodeType === Node.TEXT_NODE).map(child => child.textContent).join('').trim());
      check(actual === formatKpi(key, after[key]), `${pair.id}/${category} ${key} KPI must be recomputed from document IDs: ${actual}`);
      const detail = await page.locator(`[data-kpi="${key}"] .kpi-detail`).innerText();
      check(detail === `Baseline ${formatKpi(key, before[key])} → H2L ${formatKpi(key, after[key])}`, `${pair.id}/${category} ${key} before/after detail`);
    }
  };
  check(await page.evaluate(() => Object.keys(charts).length) === 5, 'All five charts must initialize');
  const choices = await page.locator('#pair-select option').evaluateAll(options => options.map(option => option.value));
  check(JSON.stringify(choices) === JSON.stringify(['all', 'bm25', 'dense', 'hyde', 'hybrid']), 'Pair selector must contain the four Baseline/H2L backbone pairs');
  for (const pair of data.pairs) {
    await page.locator('#pair-select').selectOption(pair.id);
    await assertSingleKpis(pair);
    check(await page.locator('#rain-table tbody tr').count() === 101, `${pair.id}: 101 historical records`);
    check(await page.locator('#matrix-table tbody tr').count() === 2, `${pair.id}: exactly two systems`);
    const scatter = await page.evaluate(() => charts.matrix.getOption().series.filter(series => series.type === 'scatter').flatMap(series => series.data));
    for (const point of scatter) {
      const expected = expectedMetric(point.systemId, 'all');
      equal(point.value[0], expected.recall * 100, `${pair.id} matrix Recall`);
      equal(point.value[1], expected.precision * 100, `${pair.id} matrix Precision`);
    }
    const rain = await page.evaluate(() => charts.rain.getOption().series.filter(series => series.type === 'scatter').flatMap(series => series.data));
    check(rain.length === 202, `${pair.id}: every historical row must appear in both rain distributions`);
    check(await page.evaluate(() => {
      const axis = charts.rain.getOption().xAxis[0];
      return axis.axisLabel.formatter(0).includes('Baseline') && axis.axisLabel.formatter(1).includes('H2L') && axis.min === -1;
    }), `${pair.id}: raincloud system labels must align with integer ticks`);
    for (const point of rain) {
      const row = systemMap[point.systemId].cases.find(row => row.id === point.caseId);
      equal(point.value[1], rawMetrics([row]).fp, `${pair.id}/${point.caseId} FP dot`);
    }
  }
  const hyde = data.pairs.find(pair => pair.id === 'hyde');
  check(expectedMetric(hyde.after, 'all').precision < expectedMetric(hyde.before, 'all').precision, 'Real HyDE decline must remain visible');
  await page.locator('#pair-select').selectOption('all');
  check(await page.locator('#matrix-table tbody tr').count() === 8, 'All-pair mode must contain eight systems');
  check(await page.locator('#rain-table tbody tr').count() === 404, 'All-pair table must keep four distinct comparisons');
  for (const key of ['precision', 'f1', 'fp', 'fp_per_tp']) {
    const rendered = await page.locator(`[data-kpi="${key}"] .kpi-pair-row`).allInnerTexts();
    check(rendered.length === 4, `All-pair ${key} must have four separate KPI rows`);
    for (let index = 0; index < data.pairs.length; index += 1) {
      const pair = data.pairs[index];
      const before = expectedMetric(pair.before, 'all');
      const after = expectedMetric(pair.after, 'all');
      check(rendered[index].includes(pair.label) && rendered[index].includes(`${formatKpi(key, before[key])} → ${formatKpi(key, after[key])}`), `All-pair ${key} must preserve ${pair.id} values`);
    }
  }
  await page.locator('#pair-select').selectOption('hybrid');
  const hybrid = data.pairs.find(pair => pair.id === 'hybrid');
  const categories = await page.locator('#category option').evaluateAll(options => options.map(option => option.value));
  for (const category of categories) {
    await page.locator('#category').selectOption(category);
    await assertSingleKpis(hybrid, category);
    check(await page.locator('#rain-table tbody tr').count() === rowsFor(systemMap[hybrid.before], category).length, `${category}: Rain table must follow gold category selection`);
  }
  await page.locator('#category').selectOption('10');
  await page.locator('#rain-modes button[data-value="fn"]').click();
  await page.locator('#explore-dots').click();
  await page.locator('#rain-dialog').waitFor({ state: 'visible' });
  check(await page.locator('#case-select option').count() === rowsFor(systemMap[hybrid.before], '10').length, 'Expanded Raincloud must preserve category scope');
  const selected = await page.locator('#case-select').inputValue();
  const assertCase = async (pairId, caseId) => {
    const pair = data.pairs.find(pair => pair.id === pairId);
    const before = rawMetrics([systemMap[pair.before].cases.find(row => row.id === caseId)]);
    const after = rawMetrics([systemMap[pair.after].cases.find(row => row.id === caseId)]);
    await page.waitForFunction(({ label, caseId }) => {
      const text = document.getElementById('case-reading').textContent;
      return text.includes(label) && text.includes(caseId);
    }, { label: pair.label, caseId });
    const reading = await page.locator('#case-reading').innerText();
    check(reading.includes(pair.label) && reading.includes(caseId), 'Expanded reading must identify the selected pair and historical record');
    for (const key of ['tp', 'fp', 'fn']) check(reading.includes(`${key.toUpperCase()} ${before[key]} → ${after[key]}`), `${caseId} actual paired ${key}`);
    const cards = await page.locator('#detail-case-metrics .case-model').allInnerTexts();
    check(cards.length === 2 && cards[0].includes(`TP ${before.tp} docs`) && cards[1].includes(`FP ${after.fp} docs`), 'Expanded detail cards must contain actual document counts');
    check((await page.locator('#detail-case-codes').innerText()).includes(caseId), 'Expanded details must follow selection');
  };
  await assertCase('hybrid', selected);
  await page.locator('#next-case').click();
  const next = await page.locator('#case-select').inputValue();
  check(next !== selected, 'Next must select another historical record');
  await assertCase('hybrid', next);
  await page.locator('#previous-case').click();
  check(await page.locator('#case-select').inputValue() === selected, 'Previous must restore the original record');
  const lastCase = await page.locator('#case-select option').last().getAttribute('value');
  await page.locator('#case-select').selectOption(lastCase);
  await assertCase('hybrid', lastCase);
  await page.locator('#detail-pair').selectOption('bm25');
  await assertCase('bm25', lastCase);
  await page.locator('#detail-rain-modes button[data-value="ndcg10"]').click();
  check(await page.locator('#rain-modes button[data-value="ndcg10"]').getAttribute('aria-pressed') === 'true', 'Rain metric must stay synchronized with expanded mode');
  const detailed = await page.evaluate(() => detailChart.getOption());
  check(detailed.dataZoom.length === 2, 'Expanded Raincloud must support explicit and pointer zoom');
  const detailDots = detailed.series.filter(series => series.type === 'scatter').flatMap(series => series.data);
  check(detailDots.length === rowsFor(systemMap[data.pairs[0].before], '10').length * 2, 'Expanded view must contain both paired distributions');
  for (const point of detailDots) equal(point.value[1], systemMap[point.systemId].cases.find(row => row.id === point.caseId).ndcg10, 'Expanded nDCG@10 dot');
  await page.evaluate(() => detailChart.dispatchAction({ type: 'dataZoom', start: 20, end: 70 }));
  await page.locator('#reset-rain-zoom').click();
  check(await page.evaluate(() => detailChart.getOption().dataZoom[0].start === 0 && detailChart.getOption().dataZoom[0].end === 100), 'Reset Zoom must restore full range');
  await page.keyboard.press('Escape');
  await page.locator('#rain-dialog').waitFor({ state: 'hidden' });
  check(await page.locator('#explore-dots').evaluate(node => node === document.activeElement), 'Escape must restore focus to the expand button');
  await page.locator('#category').selectOption('all');
  const undefinedRecallCase = systemMap[hybrid.before].cases.find(row => row.relevant_document_ids.length === 0);
  check(Boolean(undefinedRecallCase), 'Actual zero-qrels test record must be present');
  await page.locator('#explore-dots').click();
  await page.locator('#detail-pair').selectOption('hybrid');
  await page.locator('#case-select').selectOption(undefinedRecallCase.id);
  await assertCase('hybrid', undefinedRecallCase.id);
  check((await page.locator('#detail-case-metrics').innerText()).includes('Recall —'), 'Zero-denominator case Recall must remain undefined');
  await page.screenshot({ path: 'output/playwright/paired-raincloud-detail.png' });
  await page.keyboard.press('Escape');
  await page.locator('#rain-modes button[data-value="fp"]').click();
  await page.locator('#pair-select').selectOption('all');
  const combinationMap = pair => {
    const groups = new Map();
    const after = new Map(systemMap[pair.after].cases.map(row => [row.id, row]));
    for (const row of systemMap[pair.before].cases) {
      const id = row.gold_categories.join('|') || 'none';
      if (!groups.has(id)) groups.set(id, { id, categories: row.gold_categories, before: [], after: [] });
      groups.get(id).before.push(row);
      groups.get(id).after.push(after.get(row.id));
    }
    return new Map([...groups].map(([id, group]) => [id, { ...group, kind: group.categories.length === 0 ? 'none' : group.categories.length === 1 ? 'single' : group.categories.length === 2 ? 'dual' : 'multiple', before: rawMetrics(group.before), after: rawMetrics(group.after) }]));
  };
  const combinations = Object.fromEntries(data.pairs.map(pair => [pair.id, combinationMap(pair)]));
  for (const kind of ['all', 'single', 'dual', 'multiple', 'none']) {
    await page.locator('#combination-kind').selectOption(kind);
    for (const metric of ['precision', 'recall', 'f1', 'ndcg10', 'tp', 'fp']) {
      await page.locator('#combination-metric').selectOption(metric);
      const series = await page.evaluate(() => charts.upset.getOption().series);
      check(series.length === 2 && series.every(item => item.type === 'bar'), 'Problem Combinations must use readable paired bars');
      for (let index = 0; index < series.length; index += 1) for (const point of series[index].data) {
        const group = combinations[point.pairId].get(point.groupId);
        check(kind === 'all' || group.kind === kind, `Problem filter ${kind} must exclude other kinds`);
        const value = group[index ? 'after' : 'before'][metric];
        if (value === null) check(point.value === null, 'Undefined combination rate must remain null');
        else equal(point.value, value * (['tp', 'fp'].includes(metric) ? 1 : 100), `Problem ${kind}/${metric} chart value`);
      }
    }
  }
  await page.locator('#combination-kind').selectOption('dual');
  const selectedGroup = await page.evaluate(() => {
    const point = charts.upset.getOption().series[0].data[0];
    charts.upset.trigger('click', { data: point });
    return point;
  });
  check(Boolean(selectedGroup), 'Dual problem group must exist');
  const group = combinations[selectedGroup.pairId].get(selectedGroup.groupId);
  const groupReading = await page.locator('#upset-reading').innerText();
  check(groupReading.includes(`${group.before.fp} → ${group.after.fp}`) && group.categories.every(code => groupReading.includes(`${code}XX`)), 'Problem click must read actual paired values and category names');
  await page.locator('#combination-kind').selectOption('all');
  await page.locator('#rose-modes button[data-value="heatmap"]').click();
  for (const metric of ['precision', 'recall', 'f1', 'ndcg10']) {
    await page.locator('#rose-metric').selectOption(metric);
    const cells = await page.evaluate(() => charts.rose.getOption().series[0].data);
    check(cells.length > 0, `${metric} heatmap must contain real category cells`);
    for (const cell of cells) equal(cell.value[2], expectedMetric(cell.systemId, cell.code)[metric] * 100, `${metric} heatmap value`);
  }
  await page.evaluate(() => {
    const point = charts.rose.getOption().series[0].data.find(point => point.code === '10');
    charts.rose.trigger('click', { data: point });
  });
  check((await page.locator('#rose-reading').innerText()).includes('10XX') && (await page.locator('#rose-reading').innerText()).includes('nDCG@10'), 'Category click must read the actual selected measure');
  await page.locator('#rose-modes button[data-value="rose"]').click();
  const roseSeries = await page.evaluate(() => charts.rose.getOption().series);
  check(roseSeries.length === 8, 'Rose overview must keep eight actual systems in four distinct panels');
  for (const series of roseSeries) for (const point of series.data) equal(point.value, expectedMetric(point.systemId, point.code).ndcg10 * 100, 'Rose category value');
  await page.locator('#category').selectOption('10');
  await page.reload();
  check(await page.locator('#pair-select').inputValue() === 'all', 'Pair deep link must survive reload');
  check(await page.locator('#category').inputValue() === '10', 'Category deep link must survive reload');
  check(await page.locator('#rose-metric').inputValue() === 'ndcg10', 'Metric deep link must survive reload');
  await page.locator('#pair-select').selectOption('hybrid');
  await page.locator('#category').selectOption('all');
  await page.locator('#rose-metric').selectOption('precision');
  await page.locator('#combination-metric').selectOption('precision');
  await page.locator('#matrix-full-scale').check();
  check(await page.evaluate(() => charts.matrix.getOption().xAxis[0].max === 100 && charts.matrix.getOption().yAxis[0].max === 100), 'Matrix must offer a full comparable 0–100% scale');
  await page.locator('#matrix-full-scale').uncheck();
  const flow = await page.evaluate(() => charts.sankey.getOption().series[0]);
  const baselineRows = systemMap[hybrid.before].cases;
  const enhancedRows = new Map(systemMap[hybrid.after].cases.map(row => [row.id, row]));
  const flowCounts = { retained: 0, baseline_only: 0, h2l_only: 0 };
  for (const row of baselineRows) {
    const beforeIds = new Set(row.retrieved_docs.map(document => document.id));
    const afterIds = new Set(enhancedRows.get(row.id).retrieved_docs.map(document => document.id));
    for (const id of beforeIds) flowCounts[afterIds.has(id) ? 'retained' : 'baseline_only'] += 1;
    for (const id of afterIds) if (!beforeIds.has(id)) flowCounts.h2l_only += 1;
  }
  for (const [name, count] of Object.entries(flowCounts)) equal(flow.data.find(node => node.name === name)?.value || 0, count, `Evidence Flow ${name}`);
  equal(flow.data.find(node => node.name === 'b:relevant').value, expectedMetric(hybrid.before, 'all').tp, 'Evidence Flow Baseline relevant');
  equal(flow.data.find(node => node.name === 'h:relevant').value, expectedMetric(hybrid.after, 'all').tp, 'Evidence Flow H2L relevant');
  check(await page.evaluate(() => {
    const series = charts.sankey.getOption().series[0];
    const node = series.data.find(node => node.depth === 2);
    charts.sankey.trigger('click', { data: node, dataType: 'node', name: node.name, seriesIndex: 0 });
    return document.getElementById('flow-reading').textContent.includes(node.display) && document.getElementById('flow-reading').textContent.includes(num(node.value));
  }), 'Evidence Flow node must expose its real document count');
  for (const id of ['matrix', 'rain', 'sankey', 'upset', 'rose']) {
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button', { name: `ดาวน์โหลด ${id} เป็น PNG`, exact: true }).click(),
    ]);
    await download.saveAs(`output/playwright/paired-${id}-export.png`);
    check(!await download.failure(), `${id} PNG export must succeed`);
  }
  await page.screenshot({ path: 'output/playwright/paired-dashboard-full.png', fullPage: true });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.locator('#pair-select').selectOption('all');
  for (const width of [320, 375, 768, 1200, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    check(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `No page overflow at ${width}px`);
    check(await page.evaluate(() => Object.values(charts).every(chart => chart.getWidth() > 0 && chart.getHeight() > 0)), `All charts must remain visible at ${width}px`);
    const allPairRain = await page.evaluate(() => {
      const rain = document.getElementById('rain'), wrapper = rain.parentElement;
      wrapper.scrollLeft = wrapper.scrollWidth;
      return {
        chartWidth: charts.rain.getWidth(),
        groups: charts.rain.getOption().series.filter(series => series.type === 'scatter').length,
        wrapperWidth: wrapper.clientWidth,
        scrollWidth: wrapper.scrollWidth,
        scrollLeft: wrapper.scrollLeft,
        legend: document.querySelector('#panel-rain .legend').textContent,
      };
    });
    check(allPairRain.groups === 8 && allPairRain.chartWidth >= 900, `All eight Raincloud groups must retain readable spacing at ${width}px`);
    check(allPairRain.legend.includes('Baseline') && allPairRain.legend.includes('H2L'), 'Raincloud legend must identify both systems');
    if (width < 900) check(allPairRain.scrollWidth > allPairRain.wrapperWidth && allPairRain.scrollLeft > 0, `Raincloud wrapper must scroll at ${width}px without page overflow`);
    await page.locator('#rain').evaluate(node => { node.parentElement.scrollLeft = 0; });
    if (width === 375) await page.screenshot({ path: 'output/playwright/paired-dashboard-mobile.png', fullPage: true });
    await page.locator('#pair-select').selectOption('hybrid');
    const singlePairRain = await page.evaluate(() => {
      const rain = document.getElementById('rain'), wrapper = rain.parentElement;
      return { minimum: parseFloat(getComputedStyle(rain).minWidth), chartWidth: charts.rain.getWidth(), wrapperWidth: wrapper.clientWidth, scrollWidth: wrapper.scrollWidth, groups: charts.rain.getOption().series.filter(series => series.type === 'scatter').length };
    });
    check(singlePairRain.minimum === 0 && singlePairRain.groups === 2, `Selecting one pair must clear the Raincloud minimum width at ${width}px`);
    check(singlePairRain.chartWidth <= singlePairRain.wrapperWidth && singlePairRain.scrollWidth <= singlePairRain.wrapperWidth, `Single-pair Raincloud must fit its wrapper at ${width}px`);
    check(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `Single-pair page must fit at ${width}px`);
    if (width === 375) {
      await page.locator('#explore-dots').click();
      const closeBox = await page.locator('#close-rain-dialog').boundingBox();
      const closeStyle = await page.locator('#close-rain-dialog').evaluate(node => ({ width: parseFloat(getComputedStyle(node).width), shrink: getComputedStyle(node).flexShrink }));
      check(closeBox.width >= 38 && closeBox.width === closeStyle.width && closeStyle.shrink === '0' && closeBox.x >= 0 && closeBox.x + closeBox.width <= width, 'Mobile modal close button must retain its declared size and remain inside the viewport');
      await page.locator('#close-rain-dialog').click();
      await page.locator('#rain-dialog').waitFor({ state: 'hidden' });
    }
    await page.locator('#pair-select').selectOption('all');
  }
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.locator('#pair-select').selectOption('hybrid');
  const clinicalUrl = page.url();
  await page.route('**/echarts.min.js', route => route.abort());
  await page.reload();
  await page.locator('#load-error').waitFor({ state: 'visible' });
  check(await page.locator('#rain-table tbody tr').count() === 101, 'Library failure must preserve actual historical tables');
  await assertSingleKpis(hybrid);
  check(await page.locator('#matrix-table tbody tr').count() === 2, 'Library failure must preserve actual aggregate tables');
  check(await page.locator('#sources .source').count() > 0, 'Recorded sources and hashes must be visible');
  await page.unroute('**/echarts.min.js');
  await page.goto(clinicalUrl);
  await page.locator('#precision-value').waitFor();
  check(errors.length === 0, errors.join('\n'));
  return { schema: data.meta.schema_version, comparisons: data.pairs.map(pair => pair.id), records: 101, charts: 5, categoryFilters: categories.length, combinationFilters: 30, pngExports: 5, responsiveWidths: [320, 375, 768, 1200, 1440], errors };
}
