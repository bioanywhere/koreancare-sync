/*
  My Beauty Profile: account storage.
  Signed-in customers: the profile lives on their Korean Care account. Every save goes to the account by itself
  (no switch), the account copy is loaded on every device where they sign in, and the copy this browser keeps for
  speed is removed when they sign out. Guests: the profile stays in this browser until they sign in; then it is
  saved to the account.
  Talks to the Shopify app proxy /apps/beauty-profile (profile/sync-app in the repository), which stores the profile
  as a private field on the customer's own Shopify account. Works with assets/bp-profile.js through the
  "bp:profile" event and localStorage, and is loaded before it. If the proxy cannot be reached, the profile keeps
  working from this browser and is saved to the account on a later visit.
*/
(function () {
  var CFG = window.BPProfileCfg
  if (!CFG) return
  var API = '/apps/beauty-profile', KEY = 'bp-beauty-profile', META = 'bp-profile-sync', STAMP = 'bp-profile-pulled'
  function get(k) { try { return JSON.parse(localStorage.getItem(k)) } catch (e) { return null } }
  function set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)) } catch (e) {} }
  // ts: time of the account copy this browser last saw; edit: last change made here; dirty: a change not yet in the
  // account; acct: the browser copy came from (or went to) an account; del: a delete the account has not confirmed
  function meta() { var m = get(META); return m ? m : { ts: 0, edit: 0, dirty: false, acct: false, del: false } }

  if (!CFG.signedIn) {
    // Signed out: a copy that belongs to an account does not stay in the browser.
    if (meta().acct) {
      try { localStorage.removeItem(KEY); localStorage.removeItem(META); sessionStorage.removeItem(STAMP); sessionStorage.removeItem('bp-match-mode') } catch (e) {}
    }
    // Guest changes are remembered so they are saved to the account at the next sign-in.
    document.addEventListener('bp:profile', function (e) {
      var m = meta(); m.edit = Date.now(); m.dirty = e.detail !== null; m.acct = false; set(META, m)
    })
    return
  }

  var timer = null
  function status(msg) { var el = document.querySelector('#bp-profile-app .bp-pf__saved'); if (el) el.textContent = msg }
  function api(method, body) {
    return fetch(API, { method: method, headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: body ? JSON.stringify(body) : undefined, credentials: 'same-origin', keepalive: true })
      .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json() })
  }
  function push() {
    var p = get(KEY)
    if (!p) return
    // consent: the customer saved the profile while signed in; the page says it is saved to the account
    api('POST', { consent: true, profile: p }).then(function (j) {
      if (!j.saved) throw new Error('not saved')
      var m = meta(); m.ts = j.ts; m.dirty = false; m.acct = true; set(META, m); status('Saved to your account')
    }).catch(function () { status('Could not reach your account. Your changes are kept on this device and will be saved on your next visit.') })
  }
  function remove() {
    api('POST', { action: 'delete' }).then(function () { var m = meta(); m.del = false; set(META, m); status('Profile deleted from your account') })
      .catch(function () { status('Could not reach your account. The profile will be deleted from it on your next visit.') })
  }
  function pull() {
    api('GET').then(function (j) {
      if (!j.signedIn) return
      try { sessionStorage.setItem(STAMP, String(Date.now())) } catch (e) {}
      var m = meta(), local = get(KEY)
      if (m.del) { remove(); return }
      // the account copy is newer than anything in this browser: use it
      if (j.profile && j.ts > (m.ts || 0) && j.ts >= (m.edit || 0)) {
        m.ts = j.ts; m.dirty = false; m.acct = true; set(META, m); set(KEY, j.profile)
        location.reload(); return
      }
      // this browser has a profile the account does not have yet (made as a guest, or a save that did not arrive)
      if (local && (m.dirty || !j.profile)) { push(); return }
      if (j.profile && !m.acct) { m.acct = true; set(META, m) }
    }).catch(function () {})
  }
  document.addEventListener('bp:profile', function (e) {
    var m = meta()
    m.edit = Date.now()
    clearTimeout(timer)
    if (e.detail === null) { m.dirty = false; m.acct = false; m.del = true; m.ts = m.edit; set(META, m); remove(); return }
    m.dirty = true; m.del = false; set(META, m)
    timer = setTimeout(push, 1200)
  })
  function start() {
    var m = meta(), last = 0
    try { last = Number(sessionStorage.getItem(STAMP)) } catch (e) {}
    if (document.getElementById('bp-profile-app') || m.dirty || m.del || Date.now() - last > 600000) pull()
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start)
  else start()
})()
