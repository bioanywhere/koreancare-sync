// Render each brand's official site with Playwright and collect header-logo candidates.
// Usage: node extract_logos.js sites.json brands_all.json out_dir [handle ...]
// Pages are treated as untrusted: we only read DOM data; nothing downloaded is executed locally.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const [sitesFile, brandsFile, outDir, ...only] = process.argv.slice(2);
const sites = JSON.parse(fs.readFileSync(sitesFile));
const brands = JSON.parse(fs.readFileSync(brandsFile));
fs.mkdirSync(outDir, { recursive: true });
const CONC = 5;

function norm(s) { return (s || '').toLowerCase().replace(/[^a-z0-9]/g, ''); }

// Runs in page: gather candidates
const COLLECT = () => {
  const out = [];
  const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return { x: r.x, y: r.y + window.scrollY, w: r.width, h: r.height, visible: r.width > 4 && r.height > 4 && cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity || 1) > 0.05 }; };
  const attrs = el => [el.id, el.getAttribute('class'), el.getAttribute('alt'), el.getAttribute('src'), el.getAttribute('aria-label'), el.getAttribute('title'), el.getAttribute('data-src'), el.getAttribute('href')].filter(Boolean).join(' ');
  const ctx = el => { let s = ''; let e = el; for (let i = 0; i < 5 && e; i++, e = e.parentElement) s += ' ' + attrs(e) + ' ' + e.tagName; return s; };
  const inHeader = el => !!el.closest('header, [class*="header" i], [id*="header" i], nav, [class*="gnb" i], [class*="top" i]');
  const homeLink = el => { const a = el.closest('a'); if (!a) return false; try { const u = new URL(a.href, location.href); return (u.pathname === '/' || /index|main/i.test(u.pathname) || u.pathname.split('/').filter(Boolean).length <= 1) && u.host === location.host; } catch (e) { return false; } };
  // serialize inline svg with computed paint
  const serSvg = svg => {
    const clone = svg.cloneNode(true);
    const src = [svg, ...svg.querySelectorAll('*')], dst = [clone, ...clone.querySelectorAll('*')];
    src.forEach((s, i) => { const d = dst[i]; if (!d || !d.setAttribute) return; const cs = getComputedStyle(s);
      if (['path','rect','circle','ellipse','polygon','polyline','line','text','tspan','use','g','svg'].includes(s.tagName.toLowerCase())) {
        if (cs.fill) d.setAttribute('fill', cs.fill); if (cs.stroke && cs.stroke !== 'none') d.setAttribute('stroke', cs.stroke);
        if (cs.strokeWidth && cs.stroke !== 'none') d.setAttribute('stroke-width', cs.strokeWidth);
        if (cs.fillRule) d.setAttribute('fill-rule', cs.fillRule);
        if (cs.opacity && cs.opacity !== '1') d.setAttribute('opacity', cs.opacity);
        if (cs.display === 'none') d.setAttribute('display', 'none');
      }});
    // resolve <use href="#id">
    clone.querySelectorAll('use').forEach(u => { const h = u.getAttribute('href') || u.getAttribute('xlink:href'); if (h && h.startsWith('#')) { const t = document.getElementById(h.slice(1)); if (t) { let defs = clone.querySelector('defs'); if (!defs) { defs = document.createElementNS('http://www.w3.org/2000/svg','defs'); clone.prepend(defs); } if (!defs.querySelector('#' + CSS.escape(h.slice(1)))) defs.appendChild(t.cloneNode(true)); } } });
    const r = svg.getBoundingClientRect();
    if (!clone.getAttribute('viewBox')) { try { const b = svg.getBBox(); if (b.width) clone.setAttribute('viewBox', `${b.x} ${b.y} ${b.width} ${b.height}`); } catch (e) {} }
    clone.setAttribute('width', Math.round(r.width)); clone.setAttribute('height', Math.round(r.height));
    clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
    return clone.outerHTML;
  };
  const push = (el, kind, extra) => { const v = vis(el); out.push(Object.assign({ kind, tag: el.tagName.toLowerCase(), ctx: ctx(el).slice(0, 400), header: inHeader(el), home: homeLink(el), ...v }, extra)); };
  document.querySelectorAll('img, picture source').forEach(el => {
    const s = el.currentSrc || el.src || el.getAttribute('srcset') || el.getAttribute('data-src'); if (!s) return;
    push(el, 'img', { src: s, srcset: el.getAttribute('srcset') || el.getAttribute('data-srcset') || '', nw: el.naturalWidth || 0, nh: el.naturalHeight || 0 });
  });
  document.querySelectorAll('svg').forEach(el => {
    const r = el.getBoundingClientRect(); if (r.width < 30 || r.y + window.scrollY > 400) return;
    if (el.closest('svg') !== el && el.parentElement.closest('svg')) return;
    push(el, 'svg', { svg: serSvg(el).slice(0, 400000) });
  });
  document.querySelectorAll('header *, [class*="logo" i], [id*="logo" i]').forEach(el => {
    const bg = getComputedStyle(el).backgroundImage; if (bg && bg.startsWith('url(')) push(el, 'bg', { src: bg.slice(4, -1).replace(/^["']|["']$/g, '') });
  });
  // also <object>/<embed> svg logos
  document.querySelectorAll('object[data], embed[src]').forEach(el => push(el, 'img', { src: el.data || el.src }));
  const meta = n => (document.querySelector(`meta[property="${n}"], meta[name="${n}"]`) || {}).content || '';
  const icons = [...document.querySelectorAll('link[rel*="icon" i]')].map(l => l.href);
  return { cands: out, og: meta('og:image'), ogsite: meta('og:site_name'), title: document.title, url: location.href, icons, text: document.body ? document.body.innerText.slice(0, 3000) : '' };
};

async function tryUrl(ctx, url, shotPath) {
  const page = await ctx.newPage();
  try {
    const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 35000 });
    await page.waitForTimeout(4500);
    // dismiss nothing; just scroll a bit and back to trigger lazy logos
    await page.evaluate(() => window.scrollTo(0, 0));
    const status = resp ? resp.status() : 0;
    const html = await page.content();
    const data = await page.evaluate(COLLECT);
    await page.screenshot({ path: shotPath, clip: { x: 0, y: 0, width: 1366, height: 260 } }).catch(() => {});
    await page.close();
    return { ok: status < 400 && html.length > 1500, status, html_len: html.length, ...data };
  } catch (e) { await page.close().catch(() => {}); return { ok: false, err: String(e).slice(0, 200) }; }
}

(async () => {
  const browser = await chromium.launch();
  const handles = Object.keys(sites).filter(h => !only.length || only.includes(h));
  let idx = 0;
  async function worker() {
    while (idx < handles.length) {
      const h = handles[idx++]; const brand = (brands[h] || h);
      const outFile = path.join(outDir, h + '.json');
      const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36', locale: 'en-US', ignoreHTTPSErrors: false });
      const attempts = [];
      let best = null;
      const urls = [...sites[h]];
      for (const u of [...urls, ...urls.map(u => 'https://web.archive.org/web/2026/' + u)]) {
        const r = await tryUrl(ctx, u, path.join(outDir, h + '_' + attempts.length + '.png'));
        const hay = norm((r.title || '') + ' ' + (r.ogsite || '') + ' ' + (r.text || '') + ' ' + (r.cands || []).map(c => c.ctx + ' ' + (c.src || '')).join(' '));
        r.brand_hit = hay.includes(norm(brand).slice(0, 6)) || hay.includes(norm(h).slice(0, 6));
        attempts.push({ url: u, ok: r.ok, status: r.status, err: r.err, title: r.title, final: r.url, brand_hit: r.brand_hit, ncand: (r.cands || []).length });
        if (r.ok && (r.cands || []).length) { best = { tried: u, ...r }; if (r.brand_hit) break; }
      }
      fs.writeFileSync(outFile, JSON.stringify({ handle: h, brand, attempts, result: best }, null, 1));
      console.log(h, '|', attempts.map(a => `${a.url.replace('https://', '')}:${a.ok ? 'OK' : 'x'}${a.brand_hit ? '+' : ''}`).join(' '), '|', best ? best.title : 'NONE');
      await ctx.close();
    }
  }
  await Promise.all(Array.from({ length: CONC }, worker));
  await browser.close();
})();
