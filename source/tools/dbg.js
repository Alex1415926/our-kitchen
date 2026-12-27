const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1200, height: 750 } });
  page.on('console', (m) => console.log('console:', m.type(), m.text().slice(0, 400)));
  page.on('pageerror', (e) => console.log('pageerror:', e.message));
  await page.goto('file:///home/user/reno3d/viewer/dist/index.html');
  for (let i = 0; i < 8; i++) { await page.waitForTimeout(5000); console.log(i, await page.evaluate(() => document.getElementById('ld-text').textContent + ' done=' + document.getElementById('loading').classList.contains('done'))); }
  await page.screenshot({ path: '/home/user/reno3d/out/shots/dbg.png' });
  await browser.close();
})();
