// usage: node shoot.js <html> <outdir> [views...]
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [html, outdir, ...views] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') console.log('console:', m.text().slice(0, 300)); });
  page.on('pageerror', (e) => console.log('pageerror:', e.message));
  await page.goto('file://' + path.resolve(html) + (process.env.HASH || ''));
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 180000 });
  await page.waitForTimeout(1500);
  for (const v of (views.length ? views : ['dollhouse'])) {
    const i = v.indexOf(':'); const name = i < 0 ? v : v.slice(0, i); const extra = i < 0 ? null : v.slice(i + 1);
    if (extra) await page.evaluate((e) => window.__app.applyState(JSON.parse(e)), extra.replace(/'/g, '"'));
    await page.evaluate((n) => window.__app.setView(n, true), name);
    await page.waitForTimeout(1200);
    await page.screenshot({ path: `${outdir}/${(process.env.PREFIX || '') + v.replace(/[:{}'",]/g, '_')}.png` });
    console.log('shot', v);
  }
  await browser.close();
})();
