"""V28 from V27: drag and drop of 1, 2 or many files on the whole page, and the bugs found by the second hunt (December
2026). Exact replacements in the HTML, each must be found exactly once; the names this script adds must not exist yet.
Helper 8 does not change.
usage: python3 -I scripts/v28_patch.py "app/Oikonomiko_Report V27.html" "app/Oikonomiko_Report V28.html"
"""
import sys

src, out = sys.argv[1:3]
html = open(src, encoding='utf-8').read()
done = []
NEW = ['$useDrop', '$dropAt', '$rdErr', '$mTplSig', '$mTplMerge']
for n in NEW:
    assert n not in html, f'{n} exists already in {src}'


def rep(name, old, new, times=1):
    global html
    c = html.count(old)
    assert c == times, f'{name}: found {c} times, expected {times}: {old[:90]!r}'
    html = html.replace(old, new)
    done.append(name)


# ================================================================ drag and drop
# Only the box «Σύρε εδώ τα αρχεία» took the files: a file dropped a little lower was not taken, and Chrome opened the
# PDF in the place of the application. Now one listener for the whole page
rep('drop: the box does not listen any more',
    '"aria-busy":h,onDragEnter:ft=>{ft.preventDefault(),h||A(!0)},onDragOver:ft=>ft.preventDefault(),onDragLeave:ft=>{ft.currentTarget.contains(ft.relatedTarget)||A(!1)},onDrop:ft=>{if(ft.preventDefault(),A(!1),!h){$multi(Array.from(ft.dataTransfer.files||[]))}},children:',
    '"aria-busy":h,children:')
rep('drop: the whole page',
    '(0,Qe.useEffect)(()=>{let f0=()=>$txNS(q=>q+1);return window.addEventListener("oikonomiko-db-changed",f0)',
    '''$useDrop({ok:!h&&!z,hi:A,say:m=>{it("report"),M(m)},go:(fl,at)=>{_==="report"?$multi(fl):(it("report"),setTimeout(()=>at.current.go(fl,at),50))}}),(0,Qe.useEffect)(()=>{let f0=()=>$txNS(q=>q+1);return window.addEventListener("oikonomiko-db-changed",f0)''')
rep('drop: the listener', 'function $useTax(y, data, rec, sig, tick) {', '''// files dropped anywhere on the page. While a file is read, a batch runs or a dialog is open they are refused (the
// cursor shows it) but still caught: otherwise Chrome opens the dropped PDF in the place of the application.
// now: {ok, go(files, at), hi(over the page), say(message)}
function $useDrop(now) {
  let $dropAt = $mr.useRef(now);
  $dropAt.current = now;
  $mr.useEffect(() => {
    let at = $dropAt, types = (e) => Array.from(e.dataTransfer?.types || []), ok = () => at.current.ok && !document.querySelector('.mail-overlay,[role="dialog"]');
    // text moved in a field and pictures dropped in an email template are not ours; a link would replace the application too
    let ours = (e) => {
      let t = types(e), el = e.target?.closest ? e.target.closest('input,textarea,[contenteditable="true"]') : null;
      return !e.defaultPrevented && (t.includes("Files") ? !(el && el.isContentEditable) : !el && t.includes("text/uri-list"));
    };
    let over = (e) => {
      if (!ours(e)) return;
      let y = types(e).includes("Files") && ok();
      e.preventDefault(), at.current.hi(y);
      y || (e.dataTransfer.dropEffect = "none");
    };
    let leave = (e) => { e.relatedTarget || at.current.hi(!1); };
    let drop = (e) => {
      at.current.hi(!1);
      if (!ours(e)) return;
      e.preventDefault();
      if (!types(e).includes("Files") || !ok()) return;
      let fl = Array.from(e.dataTransfer.files || []);
      window.scrollTo({ top: 0 });
      fl.length ? at.current.go(fl, at) : at.current.say("Δεν ήρθε αρχείο. Αποθήκευσέ το πρώτα σε έναν φάκελο (π.χ. στην Επιφάνεια εργασίας) και σύρε το από εκεί.");
    };
    let l = [["dragenter", over], ["dragover", over], ["dragleave", leave], ["drop", drop]];
    l.forEach(([k, f]) => window.addEventListener(k, f));
    return () => l.forEach(([k, f]) => window.removeEventListener(k, f));
  }, []);
}
function $useTax(y, data, rec, sig, tick) {''')

rep('drop: «Οδηγίες»', '" Ανέβασε το φετινό λογιστικό αρχείο. Αν το περσινό', '" Ανέβασε το φετινό λογιστικό αρχείο: με το κουμπί, ή σύρε το με το ποντίκι οπουδήποτε μέσα στη σελίδα (1, 2 ή πολλά μαζί). Αν το περσινό')

# ================================================================ bugs
# 1) the templates of the emails, with «Email» open on two PCs: whoever saved last wrote the whole list as it was when
#    their window opened, and a template the other PC had just added or changed was gone. Now what this window did not
#    touch is taken from the shared database
rep('1 templates of two PCs', 'async function $shMailSave(patch) {', '''// the templates as this window saw them ({id: signature}) and what it saves; cur: the ones in the shared database now
function $mTplSig(t) { return JSON.stringify([t.name, t.subject, t.body, t.html || ""]); }
function $mTplMerge(was, mine, cur) {
  if (!cur.length) return mine;
  let now = new Map(cur.map((t) => [t.id, t])), ids = new Set(mine.map((t) => t.id));
  return [...mine.map((t) => (was.same.has(t.id) ? now.get(t.id) : t)).filter(Boolean), ...cur.filter((t) => !was.ids.has(t.id) && !ids.has(t.id))];
}
async function $shMailSave(patch, was) {''')
rep('1 merged', 'patch.templates && (nx.templates = patch.templates);', 'patch.templates && (nx.templates = was ? $mTplMerge(was, patch.templates, nx.templates) : patch.templates);')
rep('1 what was saved is shown', 'await $shMetaPut((s) => ({ ...s, mail: nx }), r.size);', 'await $shMetaPut((s) => ({ ...s, mail: nx }), r.size);\n    return nx.templates;')
rep('1 passed on', '''async function $mSettingsSave(patch) {
  return $sh.cfg ? $shMailSave(patch) :''', '''async function $mSettingsSave(patch, was) {
  return $sh.cfg ? $shMailSave(patch, was) :''')
rep('1 «Αποθήκευση προτύπων»', '''      await $mSettingsSave({ templates: clean });
      setTpls(clean), setSt((s) => ({ ...s, templates: clean })),''', '''      let base = new Map(st.templates.map((x) => [x.id, $mTplSig(x)])),
        saved = await $mSettingsSave({ templates: clean }, { ids: new Set(base.keys()), same: new Set(tpls.filter((x) => base.get(x.id) === $mTplSig(x)).map((x) => x.id)) });
      Array.isArray(saved) && saved.length && (clean = saved);
      setTpls(clean), setSt((s) => ({ ...s, templates: clean })),''')
# 2) a template changed and the window closed (also with Escape, or a click beside it): the change was lost without a word,
#    although «Email πελατών» of the same window asks
rep('2 templates not saved', '''      else if (!window.confirm("Στο «Email πελατών» υπάρχουν αλλαγές με μη έγκυρο email και δεν μπορούν να αποθηκευτούν. Να κλείσει το παράθυρο χωρίς αυτές;")) return;
    }
    onClose();''', '''      else if (!window.confirm("Στο «Email πελατών» υπάρχουν αλλαγές με μη έγκυρο email και δεν μπορούν να αποθηκευτούν. Να κλείσει το παράθυρο χωρίς αυτές;")) return;
    }
    if (tpls && st.phase === "ready" && tpls.map($mTplSig).join() !== st.templates.map($mTplSig).join() && !window.confirm("Στα πρότυπα υπάρχουν αλλαγές που δεν αποθηκεύτηκαν. Να κλείσει το παράθυρο χωρίς αυτές;")) return;
    onClose();''')
# 3) a file that is broken (e.g. not downloaded to its end): the message was the English one of the library
rep('3 in words', '// files dropped anywhere on the page. While', '''// a broken file: the words of the library are English
function $rdErr(m) { return /[Α-Ωα-ωά-ώ]/.test(m) ? m : `Το αρχείο δεν διαβάζεται· μάλλον είναι χαλασμένο ή δεν κατέβηκε ολόκληρο. Κατέβασέ το ξανά και δοκίμασε πάλι. (${m})`; }
// files dropped anywhere on the page. While''')
rep('3 one file', '"Το αρχείο προστατεύεται με κωδικό. Ανέβασε ένα αντίγραφο χωρίς προστασία.":Va;', '"Το αρχείο προστατεύεται με κωδικό. Ανέβασε ένα αντίγραφο χωρίς προστασία.":$rdErr(Va);')
rep('3 two files', '/password/i.test(m2)?"Το αρχείο προστατεύεται με κωδικό.":m2}`', '/password/i.test(m2)?"Το αρχείο προστατεύεται με κωδικό.":$rdErr(m2)}`')
rep('3 many files', '"Το PDF προστατεύεται με κωδικό και δεν διαβάζεται.":er?.message||"Το αρχείο δεν διαβάστηκε.")', '"Το PDF προστατεύεται με κωδικό και δεν διαβάζεται.":$rdErr(er?.message||"Το αρχείο δεν διαβάστηκε."))')
# 4) the words of the email: «έναντι ζημιές 5.000,00 € πέρυσι»
rep('4 έναντι ζημιών', 'έναντι ${desc(P)} πέρυσι', 'έναντι ${P > 0.005 ? `κερδών ${money(P)}` : P < -0.005 ? `ζημιών ${money(P)}` : "μηδενικού αποτελέσματος"} πέρυσι')

open(out, 'w', encoding='utf-8').write(html)
print(len(done), 'replacements ->', out)
