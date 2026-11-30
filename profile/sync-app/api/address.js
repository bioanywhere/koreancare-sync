// Korean Care: the customer's DEFAULT shipping address in Shopify's own address book, for My Beauty Profile
// (theme: sections/bp-profile.liquid + assets/bp-address.js). A separate function next to api/profile.js so the
// profile and assistant code stay untouched. Reached ONLY through the Shopify app proxy /apps/beauty-profile with
// ?addr=1 (vercel.json routes those requests here). Shopify signs every proxied request and adds
// logged_in_customer_id, so a customer can read and change only their own address. Nothing is stored on this
// server, the address is never copied into the profile metafield, and request bodies are never logged.
// GET  ?addr=1                              -> { signedIn, address, count }
// POST ?addr=1  {address: MailingAddressInput} -> creates or updates the default address (setAsDefault: true)
// Env (same as api/profile.js): SHOPIFY_SHOP, SHOPIFY_CLIENT_ID, SHOPIFY_CLIENT_SECRET. Scopes: read_customers, write_customers.
const crypto = require('crypto');
const API = '2025-10';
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

module.exports = async (req, res) => {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store, private');
  res.setHeader('X-BP-Fn', 'address');
  const send = (code, body) => res.status(code).end(JSON.stringify(body));
  try {
    const shop = process.env.SHOPIFY_SHOP, secret = process.env.SHOPIFY_CLIENT_SECRET;
    if (!shop || !secret || !process.env.SHOPIFY_CLIENT_ID) return send(503, { error: 'not_configured' });
    const q = req.query || {};
    if (!verify(q, secret) || q.shop !== shop) return send(401, { error: 'bad_signature' });
    const id = q.logged_in_customer_id;
    if (!id || !/^\d+$/.test(String(id))) return send(200, { signedIn: false });
    const owner = 'gid://shopify/Customer/' + id;
    if (req.method !== 'GET' && req.method !== 'POST') return send(405, { error: 'method' });
    const d = await gql(shop, `query($id:ID!){customer(id:$id){defaultAddress{${ADDR}} addressesV2(first:50){nodes{id}}}}`, { id: owner });
    const c = d.customer || {}, cur = c.defaultAddress, count = ((c.addressesV2 || {}).nodes || []).length;
    if (req.method === 'GET') return send(200, { signedIn: true, address: pubAddr(cur), count });
    let body = req.body;
    if (typeof body === 'string') { try { body = JSON.parse(body); } catch (e) { body = null; } }
    const a = cleanAddr(body && body.address);
    if (!a) return send(400, { error: 'bad_address' });
    const r = cur
      ? (await gql(shop, `mutation($c:ID!,$i:ID!,$a:MailingAddressInput!){customerAddressUpdate(customerId:$c,addressId:$i,address:$a,setAsDefault:true){address{${ADDR}} userErrors{field message}}}`, { c: owner, i: cur.id, a })).customerAddressUpdate
      : (await gql(shop, `mutation($c:ID!,$a:MailingAddressInput!){customerAddressCreate(customerId:$c,address:$a,setAsDefault:true){address{${ADDR}} userErrors{field message}}}`, { c: owner, a })).customerAddressCreate;
    if (r.userErrors && r.userErrors.length) {
      return send(422, { error: 'invalid', fields: r.userErrors.map((e) => ({ field: Array.isArray(e.field) ? String(e.field[e.field.length - 1]) : '', message: String(e.message || '').slice(0, 200) })) });
    }
    return send(200, { signedIn: true, saved: true, address: pubAddr(r.address), count: cur ? count : count + 1 });
  } catch (e) {
    console.error('address error:', e && e.message);
    return send(502, { error: 'upstream' });
  }
};
