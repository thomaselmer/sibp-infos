// Screenshots of a design-canvas page (.dc.html) at desktop (1280 px) and phone (390 px) width, light and dark.
// Usage: node tools/prototype_render/shoot.js <page.dc.html> <out-prefix> [steps.js]
// The page must sit next to a copy of support.js (the local stand-in for the canvas runtime).
// steps.js may export async (page) => {} to click or type before the screenshot.
// Playwright is taken from the source checkout's frontend unless PW_PATH names another installation.
const path = require('path');
const pw = process.env.PW_PATH ||
  path.resolve(__dirname, '../../the-real-and-final-paragraph82b/frontend/node_modules/playwright');
const { chromium } = require(pw);

(async () => {
  const [file, out, steps] = process.argv.slice(2);
  if (!file || !out) { console.error('usage: node shoot.js <page.dc.html> <out-prefix> [steps.js]'); process.exit(2); }
  const url = 'file://' + path.resolve(file);
  const browser = await chromium.launch();
  const errors = [];
  for (const [name, w, h] of [['desktop', 1280, 900], ['phone', 390, 844]]) {
    for (const scheme of ['light', 'dark']) {
      const page = await browser.newPage({ viewport: { width: w, height: h }, colorScheme: scheme });
      page.on('pageerror', (e) => errors.push(`${name}/${scheme}: ${e.message}`));
      await page.addInitScript(() => { window.__shot = true; }); // support.js then hides the prototype's state pill
      await page.goto(url);
      await page.waitForTimeout(300);
      if (steps) await require(path.resolve(steps))(page);
      await page.waitForTimeout(600);
      await page.screenshot({ path: `${out}-${name}-${scheme}.png`, fullPage: true });
      await page.close();
    }
  }
  await browser.close();
  console.log(errors.length ? errors.join('\n') : 'no page errors');
  process.exit(errors.length ? 1 : 0);
})();
