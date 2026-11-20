// Rasterise SVG logos to PNG at 256 px height (transparent) for the sprite. Usage: node render_svg_sprite.js outDir a.svg b.svg ...
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const [out, ...files] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage();
  for (const f of files) {
    const svg = fs.readFileSync(f);
    await p.setContent('<html><body style="margin:0;background:transparent"><img id="i" style="height:256px;display:block" src="data:image/svg+xml;base64,' + svg.toString('base64') + '"></body></html>');
    await p.waitForTimeout(150);
    await (await p.$('#i')).screenshot({ path: path.join(out, path.basename(f, '.svg') + '.png'), omitBackground: true });
  }
  await b.close();
})();
