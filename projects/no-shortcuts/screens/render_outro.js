// Render the outro (Claude chat with a hole where the film plays) and the end card.
// node screens/render_outro.js <nOutro> <nCard> [v|h]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const P = path.resolve(__dirname, '..');
const [nO, nC] = [+(process.argv[2] || 110), +(process.argv[3] || 140)];
const AS = process.argv[4] || 'v', HS = AS === 'h' ? '_h' : '';
const [VW, VH] = AS === 'h' ? [1920, 1080] : [1080, 1920];
(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: VW, height: VH } });
  await page.goto('file://' + path.join(P, 'screens', 'outro' + HS + '.html'));
  await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(300);
  for (const [mode, n, dir] of [['outro', nO, 'outro'], ['card', nC, 'card']]) {
    const d = path.join(P, 'out', dir + HS); fs.mkdirSync(d, { recursive: true });
    for (let f = 0; f < n; f++) {
      await page.evaluate(([m, f]) => window.draw(m, f), [mode, f]);
      await page.waitForTimeout(f === 0 ? 300 : 0);
      await page.screenshot({ path: path.join(d, String(f).padStart(4, '0') + '.png'), omitBackground: true });
    }
  }
  await b.close();
})();
