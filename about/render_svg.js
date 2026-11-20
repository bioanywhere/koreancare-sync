// Rasterise SVG files (transparent background) for analysis: writes <file>.render.png
// Usage: node render_svg.js file1.svg file2.svg ...   (or a single .txt list file)
const { chromium } = require('playwright');
const fs = require('fs');
let files = process.argv.slice(2);
if (files.length === 1 && files[0].endsWith('.txt')) files = fs.readFileSync(files[0], 'utf8').split('\n').filter(Boolean);
(async () => {
  const b = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 700, height: 400 } });
  for (const f of files) {
    try {
      await p.setContent(`<html><body style="margin:0;background:transparent"><img id="i" style="width:600px;height:auto;display:block"></body></html>`);
      const data = fs.readFileSync(f).toString('base64');
      await p.evaluate(d => new Promise(r => { const i = document.getElementById('i'); i.onload = r; i.onerror = r; i.src = 'data:image/svg+xml;base64,' + d; }), data);
      const el = await p.$('#i');
      const box = await el.boundingBox();
      if (!box || box.height < 1) { console.log('EMPTY', f); continue; }
      await el.screenshot({ path: f + '.render.png', omitBackground: true });
    } catch (e) { console.log('ERR', f, String(e).slice(0, 100)); }
  }
  await b.close();
})();
