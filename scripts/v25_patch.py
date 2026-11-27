"""V25 from V23: only two hidden bugs fixed, nothing on the screen or in the way of working changes (the office went
back from V24 to V23 and asked for exactly this). Exact replacements in the HTML, each must be found exactly once.
usage: python3 -I scripts/v25_patch.py "app/Oikonomiko_Report V23.html" "app/Oikonomiko_Report V25.html"
"""
import sys

src, out = sys.argv[1:3]
html = open(src, encoding='utf-8').read()
done = []
# names this script adds: none may exist already (a second declaration of a function replaces the first one)
NEW = ['$mPendGet', '$mPendSet', '$mPendAll', '$MPEND_KEY', 'oikonomiko-report-mail-pending']
for n in NEW:
    assert n not in html, f'{n} exists already in {src}'


def rep(name, old, new):
    global html
    c = html.count(old)
    assert c == 1, f'{name}: found {c} times, expected 1: {old[:90]!r}'
    html = html.replace(old, new)
    done.append(name)


# 1) a client email typed or chosen while the shared database (or the helper) does not answer was lost, while the
#    screen said «Αποθηκεύτηκε». Now it waits in this browser, also after it is closed, and is written every minute and
#    at the next start. The list is read inside the lock of the shared database, so that a window of this browser
#    that still waits with an older email cannot write it over a newer one.
rep('1 pending client emails',
    '''var $mQ = { e: [], r: {}, run: null };
function $mRecChanged(a, b) {
  return !a || a.to !== b.to || (a.cc || "") !== b.cc || (a.templateId || "") !== b.templateId;
}
function $mAfterSend(entry, rec, later) {
  if (!$sh.cfg) return void (rec && $mApi("/settings", { recipients: rec }).catch((er) => console.warn(er)));
  entry && $mQ.e.push(entry), rec && Object.assign($mQ.r, rec), later || $mFlush();
}
function $mFlush() {
  return (
    $sh.cfg &&
    ($mQ.run ||
      ($mQ.run = (async () => {
        try {
          for (; $mQ.e.length || Object.keys($mQ.r).length; ) {
            let e = $mQ.e.splice(0), r = $mQ.r;
            $mQ.r = {};
            await $shMailWrite(e, r).catch((er) => console.warn(er));
          }
        } finally {
          $mQ.run = null;
        }
      })()))
  );
}''',
    '''// client emails not written yet wait in this browser (all its windows see the same list, also after it is closed)
// until the shared database or the helper takes them; only what this browser cannot keep waits in this window ($mQ.r)
var $mQ = { e: [], r: {}, run: null, retry: null }, $MPEND_KEY = "oikonomiko-report-mail-pending-v2";
function $mPendGet() {
  try {
    let p = JSON.parse(localStorage.getItem($MPEND_KEY) || "null"), o = {};
    if (p && typeof p == "object" && !Array.isArray(p))
      for (let [k, v] of Object.entries(p)) (v === null || (v && typeof v == "object" && !Array.isArray(v))) && (o[k] = v);
    return o;
  } catch {
    return {};
  }
}
function $mPendSet(p) {
  try {
    Object.keys(p).length ? localStorage.setItem($MPEND_KEY, JSON.stringify(p)) : localStorage.removeItem($MPEND_KEY);
    return !0;
  } catch {
    return !1;
  }
}
var $mPendAll = () => ({ ...$mPendGet(), ...$mQ.r });
function $mRecChanged(a, b) {
  return !a || a.to !== b.to || (a.cc || "") !== b.cc || (a.templateId || "") !== b.templateId;
}
function $mAfterSend(entry, rec, later) {
  entry && $mQ.e.push(entry);
  if (rec) {
    if ($mPendSet({ ...$mPendGet(), ...rec })) for (let k of Object.keys(rec)) delete $mQ.r[k];
    else Object.assign($mQ.r, rec);
  }
  // without the shared database each one is written at once, as before
  (later && $sh.cfg) || $mFlush();
}
function $mFlush() {
  return (
    $mQ.run ||
    ($mQ.run = (async () => {
      try {
        for (let n = 0; n < 20 && ($mQ.e.length || Object.keys($mPendAll()).length); n++) {
          let e = $mQ.e.splice(0), w = {}, take = () => (w = $mPendAll());
          try {
            // without the shared database the helper of this PC keeps the emails (and records the sent ones itself)
            $sh.cfg ? await $shMailWrite(e, take) : Object.keys(take()).length && (await $mApi("/settings", { recipients: w }));
          } catch (er) {
            $sh.cfg && ($mQ.e = [...e, ...$mQ.e]);
            console.warn("Οικονομικό Report: τα email πελατών θα αποθηκευτούν μόλις απαντήσει η βάση", er);
            clearTimeout($mQ.retry), ($mQ.retry = setTimeout($mFlush, 60000));
            break;
          }
          // written: out of the list, unless it was changed again meanwhile
          let p = $mPendGet(), same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
          for (let [k, v] of Object.entries(w)) {
            same(p[k], v) && delete p[k];
            same($mQ.r[k], v) && delete $mQ.r[k];
          }
          if (!$mPendSet(p)) break;
        }
      } finally {
        $mQ.run = null;
      }
    })())
  );
}
// what waited when this browser was closed
setTimeout(() => Object.keys($mPendGet()).length && $mFlush(), 3000);''')
rep('1 read the list inside the lock',
    '''  return $shLocked(async () => {
    await $shPull(!0);
    let st = await $shGetMeta(), files = [], ops = [], nx = null, e2 = es.map((e) => ({ ...e, pc: e.pc || $sh.pc }));''',
    '''  return $shLocked(async () => {
    await $shPull(!0);
    typeof rp == "function" && (rp = rp());
    let st = await $shGetMeta(), files = [], ops = [], nx = null, e2 = es.map((e) => ({ ...e, pc: e.pc || $sh.pc }));''')

# 2) a template changed by hand in the shared folder (with a script in it) ran the script when shown in the editor of
#    «Email»; now it is cleaned when shown too. A template saved by the application is already clean: it shows the same.
rep('2 clean when shown',
    '((el.innerHTML = html), (last.current = html), (sel.current = null), setBar(null))',
    '((el.innerHTML = $mSafe(html)), (last.current = html), (sel.current = null), setBar(null))')

open(out, 'w', encoding='utf-8').write(html)
print(len(done), 'changes:', ', '.join(done))
