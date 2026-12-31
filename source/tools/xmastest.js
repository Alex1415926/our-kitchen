// usage: node xmastest.js <html> <outdir>
// Kitchen: switches to Christmas with the Everyday / Christmas switch, screenshots the dollhouse, every spot and the
// measurements, checks that the kitchen button remembers Christmas after visiting another room, and switches back.
// It must print errors [].
const { chromium } = require('playwright');
(async () => {
  const [html, outdir] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto('file://' + html);
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 240000 });
  await page.mouse.move(5, 5); await page.waitForTimeout(500);
  await page.screenshot({ path: `${outdir}/k_dollhouse.png` });
  await page.click('#xmas-mode button[data-v="1"]'); await page.waitForTimeout(1200);
  await page.screenshot({ path: `${outdir}/x_dollhouse.png` });
  for (const v of ['enter', 'sink', 'stool', 'dining', 'sofa', 'deck']) {
    await page.click(`#viewlist button[data-view="${v}"]`); await page.waitForTimeout(2400);
    await page.screenshot({ path: `${outdir}/x_${v}.png` });
  }
  await page.click('#btn-dims'); await page.waitForTimeout(800); await page.screenshot({ path: `${outdir}/x_dims_eye.png` });
  await page.click('#viewlist button[data-view="dollhouse"]'); await page.waitForTimeout(2400);
  await page.screenshot({ path: `${outdir}/x_dims_doll.png` });
  await page.click('#btn-dims');
  const hash = await page.evaluate(() => location.hash);
  await page.click('#rooms button[data-room="laundry"]'); await page.waitForTimeout(1200);
  await page.click('#rooms button[data-room="kitchen"]'); await page.waitForTimeout(1200);
  const back = await page.evaluate(() => window.__app.state.room);
  await page.click('#viewlist button[data-view="sofa"]'); await page.waitForTimeout(2400);
  await page.click('#xmas-mode button[data-v="0"]'); await page.waitForTimeout(1200);
  await page.screenshot({ path: `${outdir}/k_sofa.png` });
  await page.click('#viewlist button[data-view="dining"]'); await page.waitForTimeout(2400);
  await page.screenshot({ path: `${outdir}/k_dining.png` });
  console.log('christmas hash:', hash, '| kitchen button after the laundry:', back, '| now:', await page.evaluate(() => window.__app.state.room));
  console.log('errors', JSON.stringify(errs));
  await browser.close();
})();
