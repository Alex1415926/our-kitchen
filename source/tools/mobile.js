const { chromium, devices } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ ...devices['iPhone 13'] });
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto('file:///home/user/reno3d/deliverable/our-new-kitchen.html');
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 240000 });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: '/home/user/reno3d/out/mobile/1_doll.png' });
  await page.tap('.marker >> nth=4'); await page.waitForTimeout(2500);
  await page.screenshot({ path: '/home/user/reno3d/out/mobile/2_sofa.png' });
  // one-finger drag to look around
  const c = await page.$('#c'); const b = await c.boundingBox();
  await page.evaluate(() => { const c = document.getElementById('c'); const fire = (t, x, y) => c.dispatchEvent(new PointerEvent(t, { pointerId: 1, pointerType: 'touch', clientX: x, clientY: y, bubbles: true })); fire('pointerdown', 250, 400); for (let i = 1; i <= 10; i++) fire('pointermove', 250 - i * 12, 400); fire('pointerup', 130, 400); });
  await page.waitForTimeout(800);
  await page.screenshot({ path: '/home/user/reno3d/out/mobile/3_looked.png' });
  console.log('errors', JSON.stringify(errs), 'view', b.width, b.height);
  await browser.close();
})();
