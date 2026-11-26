"""V24 from V23: the changes of the audit of November 2026, as exact replacements in the HTML (each must be found
exactly once, so a changed V23 stops the script instead of producing a wrong V24).
usage: python3 -I scripts/v24_patch.py "Oikonomiko_Report V23.html" "app/Oikonomiko_Report V24.html"
V23 is in the git history: git show 03e0bd9:"app/Oikonomiko_Report V23.html" > "Oikonomiko_Report V23.html"
"""
import sys

src, out = sys.argv[1:3]
html = open(src, encoding='utf-8').read()
done = []


def rep(name, old, new, n=1):
    global html
    c = html.count(old)
    assert c == n, f'{name}: found {c} times, expected {n}: {old[:90]!r}'
    html = html.replace(old, new)
    done.append(name)


# 1) the application is opened from the helper (http://127.0.0.1:47321/), not as a file. Every HTML file opened in
#    Chrome shares the storage of files, so any of them could read the token and use the helper. Opened as a file,
#    V24 only says where it opens now; it does not call the helper.
rep('1 helper address = the page itself',
    'var $MAIL_URL = "http://127.0.0.1:47321", $MAIL_KEY = "oikonomiko-report-mail-token-v1";',
    '''// V24: opened from the helper, the helper is the page itself; opened as a file, nothing is asked of the helper
var $FILE_MODE = location.protocol === "file:";
var $MAIL_URL = $FILE_MODE ? "http://127.0.0.1:1" : location.origin, $MAIL_KEY = "oikonomiko-report-mail-token-v1";
$FILE_MODE && (() => {
  let show = () => {
    let d = document.createElement("div");
    d.className = "file-mode", d.setAttribute("role", "alert");
    d.style.cssText = "position:fixed;inset:0;z-index:5000;display:grid;place-items:center;padding:16px;background:rgba(244,244,242,.98);font-family:Arial,Helvetica,sans-serif;color:#22303e";
    d.innerHTML = '<div style="max-width:560px;padding:28px;border:1px solid #dcdedb;border-radius:10px;background:#fff;font-size:15px;line-height:1.5">'
      + '<h2 style="margin:0 0 10px;font-size:20px">Η εφαρμογή ανοίγει πλέον από τον βοηθό</h2>'
      + '<p>Για ασφάλεια, από τη V24 το «Οικονομικό Report» δεν ανοίγει ως αρχείο. Άνοιξέ το από τη συντόμευση «Οικονομικό Report» στην επιφάνεια εργασίας ή με το κουμπί:</p>'
      + '<p><a class="file-mode-go" href="http://127.0.0.1:47321/" style="display:inline-block;margin:6px 0;padding:10px 16px;border-radius:8px;background:#22303e;color:#fff;text-decoration:none;font-weight:600">Άνοιγμα της εφαρμογής</a></p>'
      + '<p style="color:#5b6670;font-size:13px">Αν δεν ανοίγει, ο βοηθός σε αυτόν τον υπολογιστή δεν έχει εγκατασταθεί ή είναι παλιός: τρέξε μία φορά την «Εγκατάσταση.cmd» από τον φάκελο «Οικονομικό Report» του SERVER (βοηθός έκδοση 9).</p></div>';
    document.body.appendChild(d);
  };
  document.body ? show() : document.addEventListener("DOMContentLoaded", show);
})();''')
rep('1 no shared database in a file',
    '$sh.cfg && (setInterval($shTick, 8000), window.addEventListener("focus", $shTick), setTimeout($shTick, 300));',
    '$sh.cfg && !$FILE_MODE && (setInterval($shTick, 8000), window.addEventListener("focus", $shTick), setTimeout($shTick, 300));')
# after the code of the Windows popup: the shared database the helper of this PC already uses is connected at once
# (opened from the helper, the browser starts without the settings it had as a file)
rep('1 connect after pairing',
    '      $mSetTok(r.token), setCode(""), $sh.cfg && (($sh.ready = null), $shTick()), $mQStart(!0), await reload();',
    '''      $mSetTok(r.token), setCode("");
      if (!$sh.cfg) {
        let s2 = await $mApi("/status").catch(() => null);
        if (s2 && s2.dbRoot) {
          try { await $shConnect(s2.dbRoot, () => {}); location.reload(); return; } catch (er) { console.warn("Οικονομικό Report: σύνδεση με την κοινή βάση", er); }
        }
      }
      $sh.cfg && (($sh.ready = null), $shTick()), $mQStart(!0), await reload();''')
rep('1 the folder of the helper as the suggestion',
    '  $mr.useEffect(() => { load(); }, [load]);\n  async function connect() {',
    '  $mr.useEffect(() => { load(); }, [load]);\n  $mr.useEffect(() => { hs.phase === "ready" && !root && hs.st.dbRoot && setRoot(hs.st.dbRoot); }, [hs]);\n  async function connect() {')
# the first time in this browser (no token yet): «Κοινή βάση» opens by itself, with the code of the Windows popup
rep('1 first start opens «Κοινή βάση»',
    'let s = $useSh(), [open, setOpen] = $mr.useState(!1), cls = !$sh.cfg',
    'let s = $useSh(), [open, setOpen] = $mr.useState(() => !$FILE_MODE && !$mTok()), cls = !$sh.cfg')
rep('1 helper instructions',
    '$mj.jsx("li", { children: "Πάτησε «Ξανά». Αν ο Chrome ρωτήσει για πρόσβαση σε συσκευές του τοπικού δικτύου, επίτρεψέ την." }),',
    '$mj.jsx("li", { children: "Πάτησε «Ξανά»." }),')
rep('1 helper folder name',
    'διπλό κλικ στην «Εγκατάσταση.cmd» από τον φάκελο «Βοηθός Οικονομικό Report».',
    'διπλό κλικ στην «Εγκατάσταση.cmd» από τον φάκελο «Οικονομικό Report» του SERVER.')

# 2) client emails and sent marks that could not be written (server or helper not answering) wait in this browser,
#    also after it is closed, and are written again every minute and at the next start; before, they were lost
#    while the screen said «Αποθηκεύτηκε»
rep('2 pending client emails',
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
    '''var $mQ = { e: [], r: {}, run: null, retry: null }, $MQ_KEY = "oikonomiko-report-mail-pending-v1";
try {
  let p = JSON.parse(localStorage.getItem($MQ_KEY) || "null");
  p && (Array.isArray(p.e) && ($mQ.e = p.e), p.r && typeof p.r == "object" && !Array.isArray(p.r) && ($mQ.r = p.r));
} catch {}
function $mQKeep() {
  try { $mQ.e.length || Object.keys($mQ.r).length ? localStorage.setItem($MQ_KEY, JSON.stringify({ e: $mQ.e, r: $mQ.r })) : localStorage.removeItem($MQ_KEY); } catch {}
}
function $mRecChanged(a, b) {
  return !a || a.to !== b.to || (a.cc || "") !== b.cc || (a.templateId || "") !== b.templateId;
}
function $mAfterSend(entry, rec, later) {
  entry && $mQ.e.push(entry), rec && Object.assign($mQ.r, rec), $mQKeep(), later || $mFlush();
}
function $mFlush() {
  return (
    $mQ.run ||
    ($mQ.run = (async () => {
      try {
        for (; $mQ.e.length || Object.keys($mQ.r).length; ) {
          let e = $mQ.e.splice(0), r = $mQ.r;
          $mQ.r = {};
          try {
            // without the shared database the helper of this PC keeps the emails; it records the sent ones itself
            $sh.cfg ? await $shMailWrite(e, r) : Object.keys(r).length && (await $mApi("/settings", { recipients: r }));
          } catch (er) {
            // back, under what changed meanwhile (the newer wins), and again in a minute
            ($mQ.e = $sh.cfg ? [...e, ...$mQ.e] : $mQ.e), ($mQ.r = { ...r, ...$mQ.r });
            console.warn("Οικονομικό Report: τα email πελατών θα αποθηκευτούν μόλις απαντήσει η βάση", er);
            clearTimeout($mQ.retry), ($mQ.retry = setTimeout($mFlush, 60000));
            break;
          }
        }
      } finally {
        $mQKeep(), ($mQ.run = null);
      }
    })())
  );
}
// what waited from the last time
!$FILE_MODE && setTimeout(() => ($mQ.e.length || Object.keys($mQ.r).length) && $mFlush(), 3000);''')

# 3) a template from the shared folder is cleaned also when it is shown, not only when it is saved
rep('3 clean on load',
    '((el.innerHTML = html), (last.current = html), (sel.current = null), setBar(null))',
    '((el.innerHTML = $mSafe(html)), (last.current = html), (sel.current = null), setBar(null))')

# 5) one message for an old helper, pointing to version 9 (it pointed to the helper of V14, version 5)
rep('5 one message',
    '''var $mOLD = (st) => `Για email με εικόνα ή μορφοποίηση χρειάζεται ο νέος βοηθός (έκδοση 8)· σε αυτόν τον υπολογιστή τρέχει η έκδοση ${st.ver || "παλιά"}. Τρέξε την «Εγκατάσταση.cmd» από τον φάκελο «Βοηθός Οικονομικό Report» της V22 και ξαναπροσπάθησε.`;''',
    '''var $mOLD = (st) => `Χρειάζεται ο νέος βοηθός (έκδοση 9)· σε αυτόν τον υπολογιστή τρέχει η έκδοση ${st.ver || "παλιά"}. Τρέξε την «Εγκατάσταση.cmd» από τον φάκελο «Οικονομικό Report» του SERVER και ξαναπροσπάθησε.`;''')
OLD14 = '"Για τα Πρόχειρα του Gmail χρειάζεται η νέα έκδοση του βοηθού. Τρέξε σε αυτόν τον υπολογιστή την «Εγκατάσταση.cmd» του φακέλου «Βοηθός Οικονομικό Report» της V14 και ξαναπροσπάθησε."'
rep('5 drafts message', OLD14, '$mOLD(st)', 2)

# 6) every helper since version 4 has the queue: the way of sending without it goes (also from the helper)
rep('6 one report: queue only',
    '''  async function send() {
    setBusy("send"), setErr("");
    try {
      let { mail, recs } = await build();
      if (st.queue) {
        // into the helper's queue: the dialog closes at once and the email goes in the background
        await $mEnqueue(mail);
        $mAfterSend(null, recs), $mQNote(`Μπήκε στην ουρά: ${rq.client}`), onClose();
        return;
      }
      let r = await $mApi("/send", mail, 120000);
      $mAfterSend({ at: r.sentAt, taxId: taxId || "", client: rq.client, dates: rq.dates, to: a1.list.join(", ") }, recs);
      setSt((s) => ({ ...s, sent: [...s.sent, { at: r.sentAt, taxId, dates: rq.dates, to: a1.list.join(", ") }] }));
      setDone(`Στάλθηκε στο ${a1.list.join(", ")}${a2.list.length ? ` (κοιν. ${a2.list.join(", ")})` : ""}.`);
    } catch (e) { setErr(e.message); } finally { setBusy(!1); }
  }''',
    '''  async function send() {
    setErr("");
    if (!st.queue) return setErr($mOLD(st));
    setBusy("send");
    try {
      let { mail, recs } = await build();
      // into the helper's queue: the dialog closes at once and the email goes in the background
      await $mEnqueue(mail);
      $mAfterSend(null, recs), $mQNote(`Μπήκε στην ουρά: ${rq.client}`), onClose();
    } catch (e) { setErr(e.message); } finally { setBusy(!1); }
  }''')
rep('6 no «done» state',
    '[err, setErr] = $mr.useState(""), [done, setDone] = $mr.useState(""), init = $mr.useRef(!1),',
    '[err, setErr] = $mr.useState(""), init = $mr.useRef(!1),')
rep('6 close', 'let close = () => { typed && !busy && !done && keep(), onClose(); };', 'let close = () => { typed && !busy && keep(), onClose(); };')
rep('6 can', 'can = ready && !busy && !done && a1.list.length > 0', 'can = ready && !busy && a1.list.length > 0')
rep('6 footer',
    '''    footer: done || !ready
      ? $mj.jsx(aa, { variant: done ? "default" : "outline", onClick: onClose, children: "Κλείσιμο" })''',
    '''    footer: !ready
      ? $mj.jsx(aa, { variant: "outline", onClick: onClose, children: "Κλείσιμο" })''')
rep('6 send button', 'children: busy === "send" ? (st.queue ? "Μπαίνει στην ουρά…" : "Αποστολή…") : "Αποστολή" }),',
    'children: busy === "send" ? "Μπαίνει στην ουρά…" : "Αποστολή" }),')
rep('6 body',
    '''    children: !ready
      ? $mj.jsx($MailConnect, { st, reload })
      : done
        ? $mj.jsx("p", { className: "mail-ok", role: "status", children: done })
        : $mj.jsxs(Fragment$m, {''',
    '''    children: !ready
      ? $mj.jsx($MailConnect, { st, reload })
      : $mj.jsxs(Fragment$m, {''')
rep('6 batch: queue only (check)',
    '    if (st.ver < 8 && chosen.some((r) => tplFor(r).html)) return setErr($mOLD(st));\n',
    '    if (!st.queue || (st.ver < 8 && chosen.some((r) => tplFor(r).html))) return setErr($mOLD(st));\n')
rep('6 batch: confirm text',
    '`Θα ${st.queue ? "μπουν στην ουρά αποστολής" : "σταλούν"} ${chosen.length} email από το ${st.email}',
    '`Θα μπουν στην ουρά αποστολής ${chosen.length} email από το ${st.email}')
rep('6 batch: queue only (loop)',
    '''    let next = todo.length ? prep(todo[0]) : null;
    if (st.queue) {
      // each email goes into the helper's queue as soon as its PDF is ready; the helper sends them one by one
      try {''',
    '''    let next = todo.length ? prep(todo[0]) : null;
    // each email goes into the helper's queue as soon as its PDF is ready; the helper sends them one by one
      try {''')
start = html.index('''      setProg(dr ? `Μπήκαν ${ok} email στην ουρά για τα Πρόχειρα του Gmail.''')
a = html.index('      return;\n    }\n    try {\n      for (let j = 0; j < todo.length; j++) {', start)
b = html.index('''    setProg(`Στάλθηκαν ${ok} από ${chosen.length} email.`), setBusy(!1);\n  }\n''', a)
seg = html[a:b + len('''    setProg(`Στάλθηκαν ${ok} από ${chosen.length} email.`), setBusy(!1);\n  }\n''')]
assert seg.count('$mApi("/send"') == 1 and seg.count('for (let j = 0;') == 1 and len(seg) < 3000, len(seg)
html = html[:a] + '  }\n' + html[a + len(seg):]
done.append('6 batch: the old loop')


# 7) what was left of the sections removed in V13 and V22 («Εισαγωγή στη βάση», «Αναφορά περιόδου», «Αναφορές»):
#    functions and values of the database tab that nothing uses any more (checked with scripts/unused.js)
def cut(name, start, end, must):
    """remove from `start` up to (not including) `end`; the removed text must contain each of `must`"""
    global html
    assert html.count(start) == 1, f'{name}: start found {html.count(start)} times'
    a = html.index(start)
    b = html.index(end, a)
    seg = html[a:b]
    for x in must:
        assert x in seg, f'{name}: {x!r} not in the removed part'
    html = html[:a] + html[b:]
    done.append(name)


rep('7 «Αναφορές» toggle', '[y,A]=(0,Ua.useState)("source")', '[y]=(0,Ua.useState)("source")')
rep('7 import progress', ',[P,v]=(0,Ua.useState)("")', '')
rep('7 import progress shown', 'P||"Αποθήκευση…"', '"Αποθήκευση…"')
rep('7 period state',
    ',[_,it]=(0,Ua.useState)("month"),[z,Q]=(0,Ua.useState)(new Date().getFullYear()),[O,U]=(0,Ua.useState)(new Date().getMonth()+1),[j,et]=(0,Ua.useState)(`${new Date().getFullYear()}-01`),[lt,st]=(0,Ua.useState)(new Date().toISOString().slice(0,7))',
    '')
rep('7 import inputs', ',ct=(0,Ua.useRef)(null),Zt=(0,Ua.useRef)(null)', '')
rep('7 years', ',L=[...new Set([new Date().getFullYear(),...o.map(mt=>Number(mt.from.slice(0,4))),z])].sort((mt,Ft)=>Ft-mt)', '')
rep('7 period from the records',
    'let $t=Ft.find(ie=>ie.kind==="source");if($t){let[ie,ba]=$t.to.split("-").map(Number);Q(ie),it("month"),U(ba),et(`${ie}-01`),st($t.to.slice(0,7))}', '')
cut('7 old import and «Δημιουργία από τη βάση»', 'async function rt(mt){', 'async function $bRun(fl,src){',
    ['$saveSource(sa,Ce,_e,_t?.id)', 'function Yt(){', 'mQ(_,z,O,j,lt)'])
rep('7 period labels', 'let qt=_==="quarter"?["Α΄ τρίμηνο","Β΄ τρίμηνο","Γ΄ τρίμηνο","Δ΄ τρίμηνο"]:_==="half"?["Α΄ εξάμηνο","Β΄ εξάμηνο"]:iAt;', '')
cut('7 comparison of «Μαζικές αναφορές» (replaced by $snapDiff in V18)', ',same=(p,q)=>p===q||', ';try{let cs=await nW()',
    ['cmp=(p0,q0)=>', 'return{cf:[...new Set(cf)],fill:fl2}}'])
cut('7 period range', 'function mQ(e,t,a,i="",l=""){', 'function vS(e,t){', ['Επίλεξε έγκυρη αρχή και τέλος περιόδου.'])
rep('7 month names', 'iAt=["Ιανουάριος","Φεβρουάριος","Μάρτιος","Απρίλιος","Μάιος","Ιούνιος","Ιούλιος","Αύγουστος","Σεπτέμβριος","Οκτώβριος","Νοέμβριος","Δεκέμβριος"],', '')
rep('7 last import result', 'var $svr = null, $autoSeq = 0;', 'var $autoSeq = 0;')

# «Οδηγίες»: how it opens now; formatted templates need helper 9 like everything else
rep('help: opening',
    'className:"offline-instructions",children:[(0,Ta.jsxs)("p",{children:[(0,Ta.jsx)("strong",{children:"Αναφορά."})',
    'className:"offline-instructions",children:[(0,Ta.jsxs)("p",{children:[(0,Ta.jsx)("strong",{children:"Άνοιγμα."})," Η εφαρμογή ανοίγει από τη συντόμευση «Οικονομικό Report» στην επιφάνεια εργασίας (διεύθυνση http://127.0.0.1:47321). Την ανοίγει ο βοηθός αυτού του υπολογιστή από τον φάκελο «Οικονομικό Report» του SERVER: μια νέα έκδοση μπαίνει σε εκείνον τον φάκελο και φαίνεται σε όλους τους υπολογιστές με ανανέωση της σελίδας. Ως αρχείο δεν ανοίγει πια, για ασφάλεια."]}),(0,Ta.jsxs)("p",{children:[(0,Ta.jsx)("strong",{children:"Αναφορά."})')
rep('help: helper 9', 'τέτοια πρότυπα στέλνονται με τον βοηθό έκδοση 8."]})', 'με κλικ πάνω σε μια εικόνα αλλάζει το μέγεθός της."]})')

open(out, 'w', encoding='utf-8').write(html)
print(f'{len(done)} changes ->', out)
