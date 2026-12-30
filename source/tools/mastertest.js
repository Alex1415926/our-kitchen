// usage: node mastertest.js <html> <outdir> [views]
// Switches to the master bedroom with the menu toggle, screenshots its dollhouse, every spot and the measurements,
// checks the hash round trip, then switches back to the kitchen. It must print errors [].
const { chromium } = require('playwright');
(async () => {
  const [html, outdir, only] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto('file://' + html);
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 240000 });
  await page.mouse.move(5, 5); await page.waitForTimeout(500);
  await page.click('#rooms button[data-room="master"]'); await page.waitForTimeout(1500);
  await page.screenshot({ path: `${outdir}/m_dollhouse.png` });
  const views = only ? only.split(',') : ['door', 'bed', 'window', 'desk', 'robe'];
  for (const v of views) {
    await page.click(`#viewlist button[data-view="${v}"]`); await page.waitForTimeout(2400);
    await page.screenshot({ path: `${outdir}/m_${v}.png` });
  }
  if (!only) {
    await page.click('#viewlist button[data-view="door"]'); await page.waitForTimeout(2400);
    await page.click('#btn-dims'); await page.waitForTimeout(800); await page.screenshot({ path: `${outdir}/m_dims_eye.png` });
    await page.click('#viewlist button[data-view="dollhouse"]'); await page.waitForTimeout(2400);
    await page.screenshot({ path: `${outdir}/m_dims_doll.png` });
    await page.click('#btn-dims');
  }
  const hash = await page.evaluate(() => location.hash);
  await page.click('#rooms button[data-room="kitchen"]'); await page.waitForTimeout(1500);
  await page.screenshot({ path: `${outdir}/m_back_to_kitchen.png` });
  console.log('master hash:', hash, '| back in:', await page.evaluate(() => document.querySelector('#title .t1').textContent));
  console.log('errors', JSON.stringify(errs));
  await browser.close();
})();
