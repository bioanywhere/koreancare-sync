// Render a grid of logo files on white tiles to a PNG.
// Usage: node make_sheet.js items.json out.png [cols]
// items.json: [{"file": "/abs/path.svg|png" | null, "label": "Brand", "sub": "status"}]
const { chromium } = require('playwright');
const fs = require('fs');
const [itemsFile, out, colsArg] = process.argv.slice(2);
const items = JSON.parse(fs.readFileSync(itemsFile));
const cols = parseInt(colsArg || '8');
const esc = s => String(s || '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const tiles = items.map(it => {
  const inner = it.file ? `<img src="file://${esc(it.file)}">` : `<div class="name">${esc(it.label)}</div>`;
  return `<div class="cell"><div class="tile">${inner}</div><div class="lab">${esc(it.label)}</div><div class="sub">${esc(it.sub)}</div></div>`;
}).join('');
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
body{margin:0;padding:16px;background:#1b2330;font-family:Arial,sans-serif}
.grid{display:grid;grid-template-columns:repeat(${cols},190px);gap:12px}
.tile{width:190px;height:96px;background:#fff;border-radius:8px;display:flex;align-items:center;justify-content:center;box-sizing:border-box;padding:14px 18px}
.tile img{max-width:100%;max-height:100%;width:auto;height:auto;object-fit:contain}
.tile img[src$=".svg"]{width:100%;height:100%}
.name{font:600 15px Georgia,serif;color:#0E1A2B;text-align:center}
.lab{color:#fff;font-size:12px;margin-top:4px;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sub{color:#9fb0c8;font-size:10px;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
</style></head><body><div class="grid">${tiles}</div></body></html>`;
(async () => {
  const tmp = require('path').resolve(out).replace(/\.png$/, '') + '.html';
  fs.writeFileSync(tmp, html);
  const b = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: cols * 202 + 32, height: 400 } });
  await p.goto('file://' + tmp);
  await p.waitForTimeout(1500);
  await p.screenshot({ path: out, fullPage: true });
  await b.close();
  fs.unlinkSync(tmp);
})();
