const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await page.goto('file:///home/user/reno3d/deliverable/our-new-kitchen.html');
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 180000 });
  await page.evaluate(() => window.__app.setView('sink', true)); await page.waitForTimeout(600);
  const setCam = () => page.evaluate(() => { const a = window.__app; a.camera.position.set(4.0, 1.6, -1.2); a.camera.lookAt(7.6, 1.5, -2.4); a.invalidate(); });
  await setCam(); await page.waitForTimeout(800);
  await page.evaluate(() => { for (const m of Object.values(window.__app.COPIES)) { m.userData._e = m.envMapIntensity; m.envMapIntensity = 0; } window.__app.invalidate(); });
  await page.waitForTimeout(800);
  await page.screenshot({ path: '/home/user/reno3d/out/final2_shots/noenv.png', clip: { x: 0, y: 0, width: 1440, height: 450 } });
  await page.evaluate(() => { for (const m of Object.values(window.__app.COPIES)) { m.envMapIntensity = m.userData._e; m.lightMapIntensity = m.lightMap ? 0 : m.lightMapIntensity; } window.__app.invalidate(); });
  await page.waitForTimeout(800);
  await page.screenshot({ path: '/home/user/reno3d/out/final2_shots/nolm.png', clip: { x: 0, y: 0, width: 1440, height: 450 } });
  await browser.close();
})();
