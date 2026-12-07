// Render the 2D layers of "Being Made" from ui.html. node projects/claude-made/screens/render_ui.js <what> [scale]
// what: monitor | overlays | post | all. Reads projects/claude-made/timeline.json (written by film.py --dump).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const P = path.resolve(__dirname, '..');
const T = JSON.parse(fs.readFileSync(path.join(P, 'timeline.json')));
const what = process.argv[2] || 'all', scale = +(process.argv[3] || 1);
(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: scale });
  await page.goto('file://' + path.join(P, 'screens', 'ui.html'));
  const src = fs.readFileSync(path.join(P, 'film.py'), 'utf8').split('\n');
  await page.evaluate(s => { window.SRC = s; }, src);
  await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(300);
  const mk = d => { fs.mkdirSync(d, { recursive: true }); return d; };
  if (what === 'monitor' || what === 'all') {
    await page.evaluate(() => window.thread(0, 0, 0));
    await page.screenshot({ path: path.join(mk(path.join(P, 'screens', 'states')), 'thread_end.png') });
  }
  if (what === 'overlays' || what === 'all') {
    const d = mk(path.join(P, 'out', 'overlay'));
    for (const n of T.notes) for (let f = n.type[0]; f <= n.out[1]; f++) {
      await page.evaluate(([n, f]) => window.overlay(n, f), [n, f]);
      await page.screenshot({ path: path.join(d, String(f).padStart(4, '0') + '.png'), omitBackground: true });
    }
  }
  if (what === 'post' || what === 'all') {
    const d = mk(path.join(P, 'out', 'post'));
    const nc = T.post.code, nt = T.post.thread;
    for (let k = 0; k < nc; k++) { await page.evaluate(k => window.code(k), k); await page.screenshot({ path: path.join(d, String(k).padStart(4, '0') + '.png') }); }
    const sm = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
    for (let k = 0; k < nt; k++) {
      const s = sm((k - 6) / 70), e = sm((k - 70) / 16), dim = 0.72 * sm((k - 62) / 20);
      await page.evaluate(([s, e, dm]) => window.thread(s, e, dm), [s, e, dim]);
      await page.screenshot({ path: path.join(d, String(nc + k).padStart(4, '0') + '.png') });
    }
  }
  await b.close();
})();
