const { chromium } = require('playwright');
(async () => {
  const [html, out, px, py, pz, tx, ty, tz] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.on('pageerror', (e) => console.log('pageerror:', e.message));
  await page.goto('file://' + html);
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 180000 });
  await page.evaluate(() => window.__app.setView('sink', true));
  await page.waitForTimeout(800);
  await page.evaluate(([a, b, c, d, e, f]) => { const app = window.__app; app.camera.position.set(a, c, -b); app.camera.lookAt(d, f, -e); app.invalidate(); }, [px, py, pz, tx, ty, tz].map(Number));
  await page.waitForTimeout(1200);
  await page.screenshot({ path: out });
  await browser.close();
})();
