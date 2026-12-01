// Render an HTML file to PNG with headless Chromium. Usage: node scripts/render_html.js in.html out.png [width height]
const { chromium } = require('playwright');
(async () => {
  const [inp, out, w = '1600', h = '1000'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 });
  await p.goto('file://' + require('path').resolve(inp));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(300);
  await p.screenshot({ path: out });
  await b.close();
})();
