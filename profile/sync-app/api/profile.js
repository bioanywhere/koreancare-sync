// beauty plan profile sync. Reached ONLY through the Shopify app proxy (/apps/beauty-profile on the store).
// Shopify signs every proxied request and adds logged_in_customer_id, so a customer can read and write only
// their own profile. The profile is stored as an app-owned customer metafield ($app:beauty_profile.data, json).
// Nothing is stored on this server and request bodies are never logged.
// Env: SHOPIFY_SHOP (xxx.myshopify.com), SHOPIFY_CLIENT_ID, SHOPIFY_CLIENT_SECRET.
const crypto = require('crypto');
const API = '2025-10';
const NS = '$app:beauty_profile', KEY = 'data';
const SHAPE = { skin_type: 's', sensitivity: 's', concerns: 'a', groups: 'a', avoid: 'a', brands: 'a', types: 'a', budget: 'n', time: 's', complexity: 's' };
let token = null, tokenUntil = 0;

function verify(query, secret) {
  const sig = query.signature;
  if (typeof sig !== 'string' || !/^[0-9a-f]{64}$/.test(sig)) return false;
  const msg = Object.keys(query).filter((k) => k !== 'signature').sort()
    .map((k) => k + '=' + (Array.isArray(query[k]) ? query[k].join(',') : query[k])).join('');
  const want = crypto.createHmac('sha256', secret).update(msg).digest('hex');
  if (!crypto.timingSafeEqual(Buffer.from(want), Buffer.from(sig))) return false;
  return Math.abs(Date.now() / 1000 - Number(query.timestamp)) < 300;
}
async function getToken(shop) {
  if (token && Date.now() < tokenUntil) return token;
  const r = await fetch(`https://${shop}/admin/oauth/access_token`, {
    method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ grant_type: 'client_credentials', client_id: process.env.SHOPIFY_CLIENT_ID, client_secret: process.env.SHOPIFY_CLIENT_SECRET }),
  });
  if (!r.ok) throw new Error('token ' + r.status);
  const j = await r.json();
  token = j.access_token; tokenUntil = Date.now() + Math.max(60, (j.expires_in || 3600) - 300) * 1000;
  return token;
}
async function gql(shop, query, variables) {
  const r = await fetch(`https://${shop}/admin/api/${API}/graphql.json`, {
    method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Shopify-Access-Token': await getToken(shop) },
    body: JSON.stringify({ query, variables }),
  });
  if (r.status === 401) token = null;
  if (!r.ok) throw new Error('admin ' + r.status);
  const j = await r.json();
  if (j.errors) throw new Error('graphql');
  return j.data;
}
function clean(p) {
  const out = { v: 1 };
  if (!p || typeof p !== 'object') return out;
  for (const k of Object.keys(SHAPE)) {
    const v = p[k];
    if (SHAPE[k] === 's') out[k] = typeof v === 'string' ? v.slice(0, 40) : '';
    else if (SHAPE[k] === 'n') out[k] = Number.isFinite(v) && v >= 0 && v <= 100000 ? v : 0;
    else out[k] = Array.isArray(v) ? v.filter((x) => typeof x === 'string').slice(0, 200).map((x) => x.slice(0, 120)) : [];
  }
  // "My routine": the customer's own product list (assets/bp-subscribe.js). h handle, v variant id, w refill
  // interval in weeks, q quantity, s subscribe (true) or one time (false). Not a subscription: Shopify holds those.
  const int = (n, lo, hi, d) => (Number.isInteger(n) && n >= lo && n <= hi ? n : d);
  const isDate = (d) => typeof d === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(d);
  out.routine = Array.isArray(p.routine)
    ? p.routine.filter((x) => x && typeof x === 'object' && typeof x.h === 'string' && /^[a-z0-9][a-z0-9-]{0,254}$/.test(x.h)).slice(0, 30)
      .map((x) => {
        // o: the customer already has it (d: since when), t: used in the morning, the evening or both
        const it = { h: x.h, v: int(x.v, 1, Number.MAX_SAFE_INTEGER, 0), w: int(x.w, 0, 104, 0), q: int(x.q, 1, 10, 1), s: x.s !== false };
        if (x.o === true) { it.o = true; if (isDate(x.d)) it.d = x.d; }
        if (x.t === 'am' || x.t === 'pm' || x.t === 'both') it.t = x.t;
        if (isDate(x.b)) it.b = x.b;   // b: the day the customer started the pack in use (My plan shelf)
        if (isDate(x.u)) it.u = x.u;   // u: the day the customer said an ordered product arrived (My plans: unlocked)
        // g: the plans (goal ids) the product was added to; absent for products added outside a plan
        if (Array.isArray(x.g)) it.g = [...new Set(x.g.filter((c) => typeof c === 'string' && /^[a-z0-9-]{1,80}$/.test(c)))].slice(0, 6);
        return it;
      })
    : [];
  // have: routine steps (1-5) the customer covers with a product from elsewhere
  out.have = Array.isArray(p.have) ? [...new Set(p.have.filter((n) => Number.isInteger(n) && n >= 1 && n <= 5))] : [];
  // goals: up to 6 things to work on, in priority order (c concern handle or "x-" preference slug, w weeks, d start,
  // r review answer, rd review date, p paused since, a the goal added its preference). past: archived goals.
  // A profile saved with the older single `goal` becomes a one-item list.
  const isGoal = (g) => g && typeof g === 'object' && typeof g.c === 'string' && /^[a-z0-9-]{1,80}$/.test(g.c);
  const seen = new Set();
  out.goals = (Array.isArray(p.goals) ? p.goals : p.goal ? [p.goal] : []).filter((g) => isGoal(g) && isDate(g.d) && !seen.has(g.c) && seen.add(g.c)).slice(0, 6).map((g) => {
    const o = { c: g.c, w: int(g.w, 1, 52, 12), d: g.d };
    if (['better', 'same', 'worse'].includes(g.r)) { o.r = g.r; if (isDate(g.rd)) o.rd = g.rd; }
    if (isDate(g.p)) o.p = g.p;
    if (g.a === 1) o.a = 1;
    if (typeof g.n === 'string' && g.n.trim()) o.n = g.n.trim().slice(0, 40);   // n: the name the customer gave the plan
    return o;
  });
  out.past = (Array.isArray(p.past) ? p.past : []).filter((g) => isGoal(g) && !seen.has(g.c) && seen.add(g.c)).slice(0, 12).map((g) => ({ c: g.c, w: int(g.w, 1, 52, 12) }));
  // My plan (assets/bp-plan.js). day: today's ticked products (a morning, p evening). log: per day
  // [morning done, morning steps, evening done, evening steps], last 120 days.
  const handles = (a) => (Array.isArray(a) ? a.filter((h) => typeof h === 'string' && /^[a-z0-9][a-z0-9-]{0,254}$/.test(h)).slice(0, 30) : []);
  if (p.day && typeof p.day === 'object' && isDate(p.day.d)) out.day = { d: p.day.d, a: handles(p.day.a), p: handles(p.day.p) };
  if (p.log && typeof p.log === 'object' && !Array.isArray(p.log)) {
    out.log = {};
    Object.keys(p.log).filter(isDate).sort().slice(-120).forEach((k) => {
      const e = p.log[k];
      if (Array.isArray(e) && e.length === 4 && e.every((n) => Number.isInteger(n) && n >= 0 && n <= 30)) out.log[k] = e;
    });
  }
  return out;
}

module.exports = async (req, res) => {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store, private');
  const send = (code, body) => res.status(code).end(JSON.stringify(body));
  try {
    const shop = process.env.SHOPIFY_SHOP, secret = process.env.SHOPIFY_CLIENT_SECRET;
    if (!shop || !secret || !process.env.SHOPIFY_CLIENT_ID) return send(503, { error: 'not_configured' });
    const q = req.query || {};
    if (!verify(q, secret) || q.shop !== shop) return send(401, { error: 'bad_signature' });
    const id = q.logged_in_customer_id;
    if (!id || !/^\d+$/.test(String(id))) return send(200, { signedIn: false });
    const owner = 'gid://shopify/Customer/' + id;

    if (req.method === 'GET') {
      const d = await gql(shop, 'query($id:ID!,$ns:String!,$key:String!){customer(id:$id){metafield(namespace:$ns,key:$key){value}}}', { id: owner, ns: NS, key: KEY });
      let saved = null;
      try { saved = d.customer && d.customer.metafield ? JSON.parse(d.customer.metafield.value) : null; } catch (e) { saved = null; }
      return send(200, { signedIn: true, profile: saved ? saved.profile : null, ts: saved ? saved.ts : 0 });
    }
    if (req.method === 'POST') {
      let body = req.body;
      if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = null; } }
      if (!body || typeof body !== 'object') return send(400, { error: 'bad_body' });
      if (body.action === 'delete') {
        await gql(shop, 'mutation($m:[MetafieldIdentifierInput!]!){metafieldsDelete(metafields:$m){userErrors{message}}}', { m: [{ ownerId: owner, namespace: NS, key: KEY }] });
        return send(200, { signedIn: true, deleted: true });
      }
      if (body.consent !== true) return send(400, { error: 'consent_required' });
      const ts = Date.now();
      const value = JSON.stringify({ profile: clean(body.profile), ts, consent: new Date(ts).toISOString() });
      if (value.length > 30000) return send(413, { error: 'too_large' });
      const d = await gql(shop, 'mutation($m:[MetafieldsSetInput!]!){metafieldsSet(metafields:$m){userErrors{message}}}', { m: [{ ownerId: owner, namespace: NS, key: KEY, type: 'json', value }] });
      if (d.metafieldsSet.userErrors.length) return send(502, { error: 'save_failed' });
      return send(200, { signedIn: true, saved: true, ts });
    }
    return send(405, { error: 'method' });
  } catch (e) {
    console.error('profile sync error:', e && e.message);
    return send(502, { error: 'upstream' });
  }
};
