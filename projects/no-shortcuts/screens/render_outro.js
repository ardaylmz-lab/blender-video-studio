// Render the outro (Claude chat with a hole where the film plays) and the end card. node screens/render_outro.js <nOutro> <nCard>
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const P = path.resolve(__dirname, '..');
const [nO, nC] = [+(process.argv[2] || 110), +(process.argv[3] || 140)];
(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.goto('file://' + path.join(P, 'screens', 'outro.html'));
  await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(300);
  for (const [mode, n, dir] of [['outro', nO, 'outro'], ['card', nC, 'card']]) {
    const d = path.join(P, 'out', dir); fs.mkdirSync(d, { recursive: true });
    for (let f = 0; f < n; f++) {
      await page.evaluate(([m, f]) => window.draw(m, f), [mode, f]);
      await page.waitForTimeout(f === 0 ? 300 : 0);
      await page.screenshot({ path: path.join(d, String(f).padStart(4, '0') + '.png'), omitBackground: true });
    }
  }
  await b.close();
})();
