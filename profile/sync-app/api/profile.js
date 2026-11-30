// Korean Care profile sync. Reached ONLY through the Shopify app proxy (/apps/beauty-profile on the store).
// Shopify signs every proxied request and adds logged_in_customer_id, so a customer can read and write only
// their own profile. The profile is stored as an app-owned customer metafield ($app:beauty_profile.data, json).
// Nothing is stored on this server and request bodies are never logged.
// Env: SHOPIFY_SHOP (xxx.myshopify.com), SHOPIFY_CLIENT_ID, SHOPIFY_CLIENT_SECRET.
// Also: the customer's default shipping address in Shopify's address book (see address() below).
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
  // saved: Discover plans the customer bookmarked
  out.saved = Array.isArray(p.saved) ? [...new Set(p.saved.filter((c) => typeof c === 'string' && /^[a-z0-9-]{1,90}$/.test(c)))].slice(0, 60) : [];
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
    // src: the Discover plan this one was copied from (id, k kind, by creator name). pub: published to Discover.
    if (g.src && typeof g.src === 'object' && typeof g.src.id === 'string' && /^[a-z0-9-]{1,90}$/.test(g.src.id)) {
      o.src = { id: g.src.id, k: ['official', 'expert', 'brand', 'community'].includes(g.src.k) ? g.src.k : 'official' };
      if (typeof g.src.by === 'string' && g.src.by.trim()) o.src.by = g.src.by.trim().slice(0, 60);
    }
    if (g.pub === 1) o.pub = 1;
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
  // logr: per day, per routine (goal id) [steps done, steps], last 45 days; only routines the profile still has.
  if (p.logr && typeof p.logr === 'object' && !Array.isArray(p.logr)) {
    const ids = new Set((out.goals || []).map((g) => g.c)), lr = {};
    Object.keys(p.logr).filter(isDate).sort().slice(-45).forEach((k) => {
      const e = p.logr[k], o = {};
      if (!e || typeof e !== 'object' || Array.isArray(e)) return;
      Object.keys(e).filter((c) => ids.has(c)).slice(0, 6).forEach((c) => {
        const v = e[c];
        if (Array.isArray(v) && v.length === 2 && v.every((n) => Number.isInteger(n) && n >= 0 && n <= 30)) o[c] = v;
      });
      if (Object.keys(o).length) lr[k] = o;
    });
    if (Object.keys(lr).length) out.logr = lr;
  }
  return out;
}

/* ---- Discover: plans customers publish for others to copy, with join counts and ratings ----
   Kept in app-owned metafields on the app installation, in 8 shards (m0..m7) of at most 40 plans each. A plan holds
   no free text: goal id, product handles, weeks, and the creator's first name only if they chose to show it.
   Each customer's own ratings and joins live in their customer metafield ($app:beauty_profile.market), so a customer
   counts once. Plan ids are an HMAC of customer id and goal, so they do not reveal the customer. */
const MNS = 'beauty_plans', SHARDS = 8, PER = 40, TAGS = 3;
const isHandle = (h) => typeof h === 'string' && /^[a-z0-9][a-z0-9-]{0,254}$/.test(h);
const isGoalId = (c) => typeof c === 'string' && /^[a-z0-9-]{1,80}$/.test(c);
const isPlanId = (c) => typeof c === 'string' && /^[a-z0-9-]{1,90}$/.test(c);
const shardOf = (id) => parseInt(crypto.createHash('sha256').update(id).digest('hex').slice(0, 6), 16) % SHARDS;
async function readMarket(shop) {
  const parts = Array.from({ length: SHARDS }, (_, i) => `m${i}:metafield(namespace:"${MNS}",key:"m${i}"){value}`).join(' ');
  const d = await gql(shop, `{currentAppInstallation{id ${parts}}}`, {});
  const inst = d.currentAppInstallation, shards = [];
  for (let i = 0; i < SHARDS; i++) { let v = {}; try { v = inst['m' + i] ? JSON.parse(inst['m' + i].value) : {}; } catch (e) { v = {}; } shards.push(v && typeof v === 'object' ? v : {}); }
  return { inst: inst.id, shards };
}
async function writeShard(shop, inst, i, data) {
  const d = await gql(shop, 'mutation($m:[MetafieldsSetInput!]!){metafieldsSet(metafields:$m){userErrors{message}}}', { m: [{ ownerId: inst, namespace: MNS, key: 'm' + i, type: 'json', value: JSON.stringify(data) }] });
  if (d.metafieldsSet.userErrors.length) throw new Error('market save');
}
const publicPlan = (p) => ({ id: p.id, c: p.c, hs: p.hs, w: p.w, k: p.k, by: p.by || '', at: p.at, j: p.j || 0, rn: p.rn || 0, rs: p.rs || 0, tg: p.tg || [0, 0, 0] });
async function readMine(shop, owner) {
  const d = await gql(shop, 'query($id:ID!,$ns:String!){customer(id:$id){firstName displayName tags metafield(namespace:$ns,key:"market"){value}}}', { id: owner, ns: NS });
  let mine = {}; try { mine = d.customer && d.customer.metafield ? JSON.parse(d.customer.metafield.value) : {}; } catch (e) { mine = {}; }
  if (!mine || typeof mine !== 'object') mine = {};
  mine.rated = mine.rated && typeof mine.rated === 'object' ? mine.rated : {}; mine.joined = Array.isArray(mine.joined) ? mine.joined : [];
  return { mine, customer: d.customer || {} };
}
async function writeMine(shop, owner, mine) {
  const keys = Object.keys(mine.rated).slice(-200), rated = {}; keys.forEach((k) => { rated[k] = mine.rated[k]; });
  await gql(shop, 'mutation($m:[MetafieldsSetInput!]!){metafieldsSet(metafields:$m){userErrors{message}}}', { m: [{ ownerId: owner, namespace: NS, key: 'market', type: 'json', value: JSON.stringify({ rated, joined: mine.joined.slice(-200) }) }] });
}
async function market(req, send, shop, secret, id, body) {
  const owner = id ? 'gid://shopify/Customer/' + id : null;
  const planId = (c) => 'u' + crypto.createHmac('sha256', secret).update(id + ':' + c).digest('hex').slice(0, 14);
  if (req.method === 'GET') {
    const m = await readMarket(shop), plans = [];
    m.shards.forEach((s) => Object.keys(s).forEach((k) => plans.push(publicPlan(s[k]))));
    const out = { signedIn: !!owner, plans };
    if (owner) { const r = await readMine(shop, owner); out.rated = r.mine.rated; out.mine = plans.filter((p) => p.id === planId(p.c)).map((p) => p.id); }
    return send(200, out);
  }
  if (!owner) return send(200, { signedIn: false });
  const act = body.market;
  if (act === 'publish' || act === 'unpublish') {
    if (!isGoalId(body.c)) return send(400, { error: 'bad_plan' });
    const pid = planId(body.c), i = shardOf(pid), m = await readMarket(shop), sh = m.shards[i];
    if (act === 'unpublish') { delete sh[pid]; await writeShard(shop, m.inst, i, sh); return send(200, { signedIn: true, unpublished: pid }); }
    const hs = [...new Set((Array.isArray(body.hs) ? body.hs : []).filter(isHandle))].slice(0, 12);
    if (hs.length < 2) return send(400, { error: 'too_few_products' });
    if (!sh[pid] && Object.keys(sh).length >= PER) return send(409, { error: 'market_full' });
    const { customer } = await readMine(shop, owner), tags = customer.tags || [];
    const k = tags.includes('bp-expert') ? 'expert' : tags.includes('bp-brand') ? 'brand' : 'community';
    const by = k !== 'community' ? String(customer.displayName || '').slice(0, 60) : body.name === true ? String(customer.firstName || '').slice(0, 30) : '';
    const old = sh[pid] || {};
    sh[pid] = { id: pid, c: body.c, hs, w: Number.isInteger(body.w) && body.w >= 1 && body.w <= 52 ? body.w : 12, k, by, at: old.at || new Date().toISOString().slice(0, 10), j: old.j || 0, rn: old.rn || 0, rs: old.rs || 0, tg: old.tg || [0, 0, 0] };
    await writeShard(shop, m.inst, i, sh);
    return send(200, { signedIn: true, published: publicPlan(sh[pid]) });
  }
  if (act === 'rate' || act === 'join') {
    if (!isPlanId(body.id)) return send(400, { error: 'bad_plan' });
    const { mine } = await readMine(shop, owner);
    const official = /^bp-/.test(body.id), i = shardOf(body.id), m = await readMarket(shop), sh = m.shards[i];
    if (!sh[body.id]) {                    // official plans are made in the browser; they get a counter the first time someone rates or joins one
      if (!official || !isGoalId(body.id.slice(3)) || Object.keys(sh).length >= PER + 30) return send(404, { error: 'no_plan' });
      sh[body.id] = { id: body.id, c: body.id.slice(3), hs: [], w: 12, k: 'official', by: '', at: '', j: 0, rn: 0, rs: 0, tg: [0, 0, 0] };
    }
    const p = sh[body.id]; p.tg = Array.isArray(p.tg) ? p.tg : [0, 0, 0];
    if (act === 'join') {
      if (!mine.joined.includes(body.id)) { mine.joined.push(body.id); p.j = (p.j || 0) + 1; }
    } else {
      const stars = Number.isInteger(body.stars) && body.stars >= 1 && body.stars <= 5 ? body.stars : 0;
      if (!stars) return send(400, { error: 'bad_rating' });
      const tags = [...new Set((Array.isArray(body.tags) ? body.tags : []).filter((t) => Number.isInteger(t) && t >= 0 && t < TAGS))];
      const prev = mine.rated[body.id];
      if (Array.isArray(prev)) { p.rn = Math.max(0, (p.rn || 0) - 1); p.rs = Math.max(0, (p.rs || 0) - prev[0]); (prev[1] || []).forEach((t) => { p.tg[t] = Math.max(0, (p.tg[t] || 0) - 1); }); }
      p.rn = (p.rn || 0) + 1; p.rs = (p.rs || 0) + stars; tags.forEach((t) => { p.tg[t] = (p.tg[t] || 0) + 1; });
      mine.rated[body.id] = [stars, tags];
    }
    await writeShard(shop, m.inst, i, sh); await writeMine(shop, owner, mine);
    return send(200, { signedIn: true, plan: publicPlan(p), rated: mine.rated[body.id] || null });
  }
  return send(400, { error: 'bad_action' });
}

/* ---- Shipping address (My Beauty Profile > Shipping address, assets/bp-address.js) ----
   The customer's DEFAULT address in Shopify's own address book (the one checkout and subscriptions use). Nothing
   is stored here or in the profile metafield. Only the signed-in customer (logged_in_customer_id, signed by
   Shopify) can read or change their own address. Fields are Shopify's MailingAddressInput, with country and
   province as ISO / Shopify codes. */
const ADDR = 'id firstName lastName company address1 address2 city provinceCode countryCodeV2 zip phone formatted(withName: true, withCompany: true)';
const pubAddr = (a) => (a ? { firstName: a.firstName || '', lastName: a.lastName || '', company: a.company || '', address1: a.address1 || '', address2: a.address2 || '', city: a.city || '', provinceCode: a.provinceCode || '', countryCode: a.countryCodeV2 || '', zip: a.zip || '', phone: a.phone || '', formatted: a.formatted || [] } : null);
function cleanAddr(a) {
  if (!a || typeof a !== 'object') return null;
  const s = (v, n) => (typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n) : '');
  const o = { firstName: s(a.firstName, 100), lastName: s(a.lastName, 100), company: s(a.company, 100), address1: s(a.address1, 255), address2: s(a.address2, 255), city: s(a.city, 100), zip: s(a.zip, 20), phone: s(a.phone, 30) };
  const cc = s(a.countryCode, 2).toUpperCase(), pc = s(a.provinceCode, 10).toUpperCase();
  if (!/^[A-Z]{2}$/.test(cc)) return null;
  o.countryCode = cc;
  if (pc) { if (!/^[A-Z0-9-]{1,10}$/.test(pc)) return null; o.provinceCode = pc; }
  if (!o.lastName || !o.address1 || !o.city) return null;
  if (o.phone && !/^\+?[0-9 ().-]{6,30}$/.test(o.phone)) return null;
  return o;
}
async function address(req, send, shop, owner, body) {
  const d = await gql(shop, `query($id:ID!){customer(id:$id){defaultAddress{${ADDR}} addressesV2(first:50){nodes{id}}}}`, { id: owner });
  const c = d.customer || {}, cur = c.defaultAddress, count = ((c.addressesV2 || {}).nodes || []).length;
  if (req.method === 'GET') return send(200, { signedIn: true, address: pubAddr(cur), count });
  const a = cleanAddr(body.address);
  if (!a) return send(400, { error: 'bad_address' });
  const r = cur
    ? (await gql(shop, `mutation($c:ID!,$i:ID!,$a:MailingAddressInput!){customerAddressUpdate(customerId:$c,addressId:$i,address:$a,setAsDefault:true){address{${ADDR}} userErrors{field message}}}`, { c: owner, i: cur.id, a })).customerAddressUpdate
    : (await gql(shop, `mutation($c:ID!,$a:MailingAddressInput!){customerAddressCreate(customerId:$c,address:$a,setAsDefault:true){address{${ADDR}} userErrors{field message}}}`, { c: owner, a })).customerAddressCreate;
  if (r.userErrors && r.userErrors.length) {
    // field names only (e.g. "zip", "phone"); Shopify's messages are shown as they are
    return send(422, { error: 'invalid', fields: r.userErrors.map((e) => ({ field: Array.isArray(e.field) ? String(e.field[e.field.length - 1]) : '', message: String(e.message || '').slice(0, 200) })) });
  }
  return send(200, { signedIn: true, saved: true, address: pubAddr(r.address), count: cur ? count : count + 1 });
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
    const id = q.logged_in_customer_id, known = !!id && /^\d+$/.test(String(id));
    let mbody = req.body;
    if (typeof mbody === 'string') { try { mbody = JSON.parse(mbody); } catch (e) { mbody = null; } }
    if ((req.method === 'GET' && q.market) || (req.method === 'POST' && mbody && typeof mbody === 'object' && mbody.market)) return await market(req, send, shop, secret, known ? String(id) : '', mbody || {});
    if (!known) return send(200, { signedIn: false });
    const owner = 'gid://shopify/Customer/' + id;
    if ((req.method === 'GET' && q.addr) || (req.method === 'POST' && mbody && typeof mbody === 'object' && mbody.addr === 'save')) return await address(req, send, shop, owner, mbody || {});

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
