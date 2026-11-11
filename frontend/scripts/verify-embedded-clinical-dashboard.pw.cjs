async (page) => {
  const check = (condition, message) => { if (!condition) throw new Error(message); };
  const origin = /^https?:/.test(page.url()) ? new URL(page.url()).origin : 'http://127.0.0.1:5174';
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const appUrl = `${origin}/visualize?vizScope=overall&vizOverall=comparison#/visualizations`;
  const comparison = () => page.frames().find(frame => frame.url().includes('/clinical-dashboard.html'));
  const waitForComparison = async () => {
    await page.locator('.ve-research iframe').waitFor();
    await comparison().locator('#precision-value').waitFor();
    await comparison().evaluate(() => document.fonts.ready);
  };
  const settleFrameHeight = async () => {
    await page.waitForFunction(() => {
      const frame = document.querySelector('.ve-research iframe');
      if (!frame?.contentDocument?.body) return false;
      return Math.abs(frame.clientHeight - frame.contentDocument.body.scrollHeight) < 3;
    });
    return page.locator('.ve-research iframe').evaluate(frame => frame.offsetHeight);
  };
  const modalGeometry = () => page.evaluate(() => {
    const frame = document.querySelector('.ve-research iframe');
    const offset = frame.getBoundingClientRect();
    const rect = selector => {
      const bounds = frame.contentDocument.querySelector(selector).getBoundingClientRect();
      return { top: bounds.top + offset.top, bottom: bounds.bottom + offset.top, left: bounds.left + offset.left, right: bounds.right + offset.left, height: bounds.height, width: bounds.width };
    };
    const headerBottom = [...document.querySelectorAll('header, [role="banner"]')]
      .filter(node => ['fixed', 'sticky'].includes(getComputedStyle(node).position))
      .reduce((bottom, node) => Math.max(bottom, node.getBoundingClientRect().bottom), 0);
    return { viewport: { width: innerWidth, height: innerHeight }, headerBottom, dialog: rect('#rain-dialog'), plot: rect('#rain-detail'), close: rect('#close-rain-dialog') };
  });
  const assertModalGeometry = geometry => {
    const { width, height } = geometry.viewport;
    check(geometry.dialog.top >= geometry.headerBottom, `${width}px: modal must clear the app header`);
    check(geometry.dialog.bottom <= height + 1, `${width}px: modal must fit the host viewport`);
    check(geometry.dialog.left >= 0 && geometry.dialog.right <= width + 1, `${width}px: modal must fit horizontally`);
    check(geometry.close.top >= geometry.headerBottom && geometry.close.bottom <= height, `${width}px: close button must remain visible below the header`);
    check(geometry.close.width >= 38, `${width}px: close button must not shrink below the mobile touch target`);
    check(geometry.plot.height >= 260 && geometry.plot.height <= height, `${width}px: plot must have a useful height based on the host viewport`);
  };

  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto(appUrl);
  await page.getByRole('heading', { name: 'Clinical Analytics', exact: true }).waitFor();
  check(await page.locator('.ve-scope button').count() === 2, 'Current Case and Overall Evaluation must be separate modes');
  await waitForComparison();

  await page.getByRole('button', { name: /^Current Case/ }).click();
  await page.getByRole('heading', { name: 'No Current Assessment', exact: true }).waitFor();
  check(await page.locator('.ve-research iframe').count() === 0, 'Recorded evaluation must never substitute for an absent current assessment');
  await page.reload();
  await page.getByRole('heading', { name: 'No Current Assessment', exact: true }).waitFor();
  check(new URL(page.url()).searchParams.get('vizScope') === 'case', 'Current Case selection must survive reload');
  await page.getByRole('button', { name: /^Overall Evaluation/ }).click();
  await waitForComparison();
  await page.getByRole('button', { name: 'Metric Explorer', exact: true }).click();
  check(await page.locator('.ve-research iframe').count() === 0, 'Metric Explorer must replace Model Comparison');
  await page.reload();
  check(await page.getByRole('button', { name: 'Metric Explorer', exact: true }).getAttribute('aria-pressed') === 'true', 'Overall subview must survive reload');
  await page.getByRole('button', { name: 'Model Comparison', exact: true }).click();
  await waitForComparison();

  const navigation = page.getByRole('navigation', { name: 'เมนูหลัก' });
  await navigation.getByRole('button', { name: /^ทบทวนเคส/ }).click();
  await page.waitForURL(url => url.hash === '#/analysis');
  await page.locator('.ve-scope').waitFor({ state: 'detached' });
  check(await page.locator('.ve-scope').count() === 0, 'Sidebar must leave Visualize for Case Review');
  await navigation.getByRole('button', { name: /^Visualize/ }).click();
  await page.getByRole('heading', { name: 'Clinical Analytics', exact: true }).waitFor();
  await waitForComparison();
  await page.goBack();
  await page.waitForURL(url => url.hash === '#/analysis');
  await page.locator('.ve-scope').waitFor({ state: 'detached' });
  check(await page.locator('.ve-scope').count() === 0, 'Browser Back must restore the Case Review route');
  await page.goForward();
  await page.getByRole('heading', { name: 'Clinical Analytics', exact: true }).waitFor();
  await waitForComparison();
  await page.reload();
  await waitForComparison();
  check(new URL(page.url()).hash === '#/visualizations', 'Visualize route must survive reload');

  await comparison().locator('#pair-select').selectOption('all');
  const allPairsHeight = await settleFrameHeight();
  await comparison().locator('#pair-select').selectOption('hybrid');
  const singlePairHeight = await settleFrameHeight();
  check(allPairsHeight > singlePairHeight + 500, 'Iframe must shrink when changing from all pairs to one pair');
  await page.setViewportSize({ width: 375, height: 812 });
  await comparison().locator('#rain').waitFor();
  const mobileHeight = await settleFrameHeight();
  await page.setViewportSize({ width: 1280, height: 900 });
  const desktopHeight = await settleFrameHeight();
  check(mobileHeight > desktopHeight + 100, 'Iframe must shrink when returning from mobile to desktop');

  const modalResults = [];
  for (const size of [{ width: 1280, height: 900 }, { width: 375, height: 812 }]) {
    await page.setViewportSize(size);
    const frame = comparison();
    await frame.getByRole('button', { name: 'Explore Case Dots', exact: true }).click();
    await frame.locator('#rain-detail canvas').waitFor();
    await page.waitForFunction(() => {
      const frame = document.querySelector('.ve-research iframe');
      return frame.contentDocument.querySelector('dialog').getBoundingClientRect().height < innerHeight;
    });
    const geometry = await modalGeometry();
    assertModalGeometry(geometry);
    const before = await frame.locator('#case-select').inputValue();
    await frame.locator('#rain-dialog').evaluate(dialog => dialog.scrollTo(0, dialog.scrollHeight));
    await frame.getByRole('button', { name: 'Next', exact: true }).click();
    const selected = await frame.locator('#case-select').inputValue();
    check(selected && selected !== before, `${size.width}px: Next must select another real test record`);
    check((await frame.locator('#detail-case-codes').innerText()).includes(selected), `${size.width}px: selected record details must update`);
    await frame.locator('#rain-dialog').evaluate(dialog => dialog.scrollTo(0, 0));
    await page.evaluate(() => scrollBy(0, 160));
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(resolve)));
    assertModalGeometry(await modalGeometry());
    await page.screenshot({ path: `output/playwright/embedded-rain-${size.width}.png` });
    await frame.getByRole('button', { name: 'ปิดหน้าต่างสำรวจจุด', exact: true }).click();
    check(!await frame.locator('#rain-dialog').evaluate(dialog => dialog.open), `${size.width}px: actual close button click must close the modal`);
    modalResults.push({ ...geometry, selected, closed: true });
  }
  check(errors.length === 0, `Page errors: ${errors.join('; ')}`);
  return { navigation: 'sidebar, current/overall, reload, browser back/forward passed', iframeHeights: { allPairsHeight, singlePairHeight, mobileHeight, desktopHeight }, modalResults, pageErrors: errors };
}
