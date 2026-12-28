// usage: node laundrytest.js <html> <outdir>
// Switches to the bath & laundry with the menu toggle, screenshots its dollhouse, every spot and the measurements,
// then switches back to the kitchen. It must print errors [].
const { chromium } = require('playwright');
(async () => {
  const [html, outdir] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto('file://' + html);
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 180000 });
  await page.mouse.move(5, 5); await page.waitForTimeout(500);
  await page.click('#rooms button[data-room="laundry"]'); await page.waitForTimeout(1500);
  await page.screenshot({ path: `${outdir}/l_dollhouse.png` });
  for (const v of ['door', 'vanity', 'shower', 'washer']) {
    await page.click(`#viewlist button[data-view="${v}"]`); await page.waitForTimeout(2400);
    await page.screenshot({ path: `${outdir}/l_${v}.png` });
  }
  // door: open (vanity-side hinge), then washer-side hinge (stops short), seen from the vanity spot and the dollhouse
  await page.click('#viewlist button[data-view="vanity"]'); await page.waitForTimeout(2400);
  await page.click('#door-open button[data-v="open"]'); await page.waitForTimeout(1400);
  await page.screenshot({ path: `${outdir}/l_door_open_L.png` });
  await page.click('#door-hinge button[data-v="R"]'); await page.waitForTimeout(1400);
  await page.screenshot({ path: `${outdir}/l_door_open_R.png` });
  const door = await page.evaluate(() => ({ ...window.__app.doorState, note: document.getElementById('door-note').textContent }));
  console.log('door', JSON.stringify(door));
  await page.click('#door-hinge button[data-v="L"]'); await page.waitForTimeout(1400);
  await page.click('#viewlist button[data-view="dollhouse"]'); await page.waitForTimeout(2400);
  await page.screenshot({ path: `${outdir}/l_door_doll.png` });
  await page.click('#door-open button[data-v="closed"]'); await page.waitForTimeout(1400);
  await page.click('#viewlist button[data-view="washer"]'); await page.waitForTimeout(2400);
  await page.click('#btn-dims'); await page.waitForTimeout(800); await page.screenshot({ path: `${outdir}/l_dims_eye.png` });
  await page.click('#viewlist button[data-view="dollhouse"]'); await page.waitForTimeout(2400);
  await page.screenshot({ path: `${outdir}/l_dims_doll.png` });
  await page.click('#btn-dims');
  const hash = await page.evaluate(() => location.hash);
  await page.click('#rooms button[data-room="kitchen"]'); await page.waitForTimeout(1500);
  await page.screenshot({ path: `${outdir}/l_back_to_kitchen.png` });
  console.log('laundry hash:', hash, '| back in:', await page.evaluate(() => document.querySelector('#title .t1').textContent));
  console.log('errors', JSON.stringify(errs));
  await browser.close();
})();
