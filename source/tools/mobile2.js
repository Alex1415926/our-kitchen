const { chromium, devices } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ ...devices['iPhone 13'] });
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto('file://' + process.argv[2]);
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 240000 });
  await page.evaluate(() => window.dispatchEvent(new Event('pointermove'))); await page.waitForTimeout(1500);
  await page.screenshot({ path: '/home/user/reno3d/out/mobile/m1_doll.png' });
  await page.tap('.marker >> nth=1'); await page.waitForTimeout(2600);
  await page.screenshot({ path: '/home/user/reno3d/out/mobile/m2_sink.png' });
  const fov0 = await page.evaluate(() => window.__app.camera.fov);
  await page.evaluate(() => {   // pinch out with two fingers
    const c = document.getElementById('c'); const f = (t, id, x, y) => c.dispatchEvent(new PointerEvent(t, { pointerId: id, pointerType: 'touch', clientX: x, clientY: y, bubbles: true }));
    f('pointerdown', 11, 150, 300); f('pointerdown', 12, 240, 300);
    for (let i = 1; i <= 8; i++) { f('pointermove', 11, 150 - i * 8, 300); f('pointermove', 12, 240 + i * 8, 300); }
    f('pointerup', 11, 86, 300); f('pointerup', 12, 304, 300);
  });
  const fov1 = await page.evaluate(() => window.__app.camera.fov);
  const p0 = await page.evaluate(() => window.__app.camera.position.toArray().map((v) => +v.toFixed(2)));
  await page.evaluate(() => {   // quick tap on the floor ahead
    const c = document.getElementById('c'); const f = (t, x, y) => c.dispatchEvent(new PointerEvent(t, { pointerId: 21, pointerType: 'touch', clientX: x, clientY: y, bubbles: true }));
    f('pointerdown', 195, 600); f('pointerup', 195, 600);
  });
  await page.waitForTimeout(1400);
  const p1 = await page.evaluate(() => window.__app.camera.position.toArray().map((v) => +v.toFixed(2)));
  await page.screenshot({ path: '/home/user/reno3d/out/mobile/m3_walked.png' });
  await page.click('#btn-vmin'); await page.waitForTimeout(500);
  await page.screenshot({ path: '/home/user/reno3d/out/mobile/m4_menu.png' });
  console.log('pinch fov', fov0, '->', fov1.toFixed(1), '| tap-walk', JSON.stringify(p0), '->', JSON.stringify(p1), '| hint:', await page.evaluate(() => document.getElementById('hint').textContent));
  console.log('errors', JSON.stringify(errs));
  await browser.close();
})();
