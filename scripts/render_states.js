// Render many states of one HTML page: node scripts/render_states.js page.html outdir w h state1 state2 ...
// SCALE=3 in the environment renders at 3x device pixels (for screens the camera gets close to).
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [page, out, w, h, ...states] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +(process.env.SCALE || 1) });
  for (const s of states) {
    await p.goto('file://' + path.resolve(page) + '?s=' + s);
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(120);
    await p.screenshot({ path: path.join(out, s + '.png') });
  }
  await b.close();
})();
