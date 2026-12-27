const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto('file://' + process.argv[2]);
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 180000 });
  await page.mouse.move(5, 5); await page.waitForTimeout(800);
  await page.screenshot({ path: '/home/user/reno3d/out/v3/ui_doll.png' });
  await page.click('#btn-vmin'); await page.waitForTimeout(500);
  await page.screenshot({ path: '/home/user/reno3d/out/v3/ui_min.png' });
  await page.click('#btn-vmin'); await page.waitForTimeout(300);
  await page.click('#views button[data-view="sofa"]'); await page.waitForTimeout(2500);
  await page.screenshot({ path: '/home/user/reno3d/out/v3/ui_sofa.png' });
  console.log('errors', JSON.stringify(errs));
  await browser.close();
})();
