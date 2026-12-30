// usage: node mobile_master.js <html> <outdir>   iPhone 13: opens the menu, switches to the master bedroom, opens the foot-of-the-bed view. Must print errors [].
const { chromium, devices } = require('playwright');
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ ...devices['iPhone 13'] });
  const page = await ctx.newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(e.message));
  await page.goto('file://' + process.argv[2]);
  await page.waitForFunction(() => document.getElementById('loading').classList.contains('done'), null, { timeout: 240000 });
  await page.tap('#btn-vmin'); await page.waitForTimeout(600);
  await page.screenshot({ path: process.argv[3] + '/mob_menu_open.png' });
  await page.tap('#rooms button[data-room="master"]'); await page.waitForTimeout(1500);
  await page.screenshot({ path: process.argv[3] + '/mob_master_menu.png' });
  await page.tap('#viewlist button[data-view="bed"]'); await page.waitForTimeout(2600);
  await page.screenshot({ path: process.argv[3] + '/mob_master_vanity.png' });
  console.log('errors', JSON.stringify(errs));
  await browser.close();
})();
