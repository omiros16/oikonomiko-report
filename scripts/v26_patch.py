"""V26 from V25: «Φορολογητέο αποτέλεσμα» in the report (the office asked for it, December 2026). Exact replacements in
the HTML, each must be found exactly once; the names this script adds must not exist yet.
usage: python3 -I scripts/v26_patch.py "app/Oikonomiko_Report V25.html" "app/Oikonomiko_Report V26.html"

What the office decided:
- a checkbox «Φορολογητέο αποτέλεσμα» next to «Έλεγξα την επιχείρηση…», only for a period from 01/01 of its year;
  checked by itself for 01/01–30/11, and the user may change it. The card «Φορολογητέο αποτέλεσμα» (result − losses
  of the previous year) takes the place of «Μικτό κέρδος επί κόστους»; «ΠΑΓΙΑ» gets the row «Ζημιές προηγούμενου
  έτους». Without it the report and its PDF are as in V25.
- the loss only when certain: last year's whole year in the database (ending 31/12; from 01/01, or from the start of
  the business as confirmed once for the client) gives its taxable result when negative; this year's file gives its
  line «ΖΗΜΙΕΣ ΠΡΟΗΓΟΥΜΕΝΟΥ ΕΤΟΥΣ» (a dash there means «not entered», not 0); what was typed before for the client and
  the year; what is typed now in «Περσινά στοιχεία (χειροκίνητα)». Different amounts: no report until the right one
  is typed.
- «Μαζικές αναφορές»: «Φορολογητέο αποτέλεσμα» only in the 11-month reports (default), in every period from 01/01,
  or none; a client without a certain loss is listed «needs a check» and gets no report.
"""
import sys

src, out = sys.argv[1:3]
html = open(src, encoding='utf-8').read()
done = []
NEW = ['$txYear', '$txAuto', '$txR2', '$txFromDb', '$txFromFile', '$txStored', '$txPick', '$txFor', '$txWhy', '$txMsg',
       '$txSave', '$useTax', '$TaxNote', '$txSrcT', '$txU', '$txM', '$txN', '$txKp', '$txKm', '$txOn', '$txY', '$txR',
       '$txLoss', '$txManual', '$txUser', '$btx', '$tax', '$tqv', '$taw', 'paper-loss', 'tax-check', 'batch-tax']
for n in NEW:
    assert n not in html, f'{n} exists already in {src}'


def rep(name, old, new):
    global html
    c = html.count(old)
    assert c == 1, f'{name}: found {c} times, expected 1: {old[:90]!r}'
    html = html.replace(old, new)
    done.append(name)


# ---------------------------------------------------------------- 1) the accounting result: the taxable result too
# «ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ» and «ΚΑΘΑΡΑ ΚΕΡΔΗ / ΚΑΘΑΡΕΣ ΖΗΜΙΕΣ» are kept with the record, to check the losses with
# them. Read without the warnings of the reader (its «different amounts» warning would go into the report's notes).
rep('1 read the taxable result',
    'let f=n(["ΖΗΜΙΕΣ ΠΡΟΗΓΟΥΜΕΝΟΥ ΕΤΟΥΣ"],!0),X=n(["ΑΓΟΡΕΣ ΠΑΓΙΩΝ"],!0),M={costOfSales:c.value,operatingExpenses:r.value,priorYearLoss:f.value,fixedAssets:X.value};',
    'let f=n(["ΖΗΜΙΕΣ ΠΡΟΗΓΟΥΜΕΝΟΥ ΕΤΟΥΣ"],!0),X=n(["ΑΓΟΡΕΣ ΠΑΓΙΩΝ"],!0),$taw=a.length,$tqv=n(["ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ"]),M=(a.length=$taw,{costOfSales:c.value,operatingExpenses:r.value,priorYearLoss:f.value,fixedAssets:X.value,taxable:$tqv.value,net:I.value});')
rep('1 keep them with the record',
    'accounting:Ve.object({costOfSales:Oe,operatingExpenses:Oe,priorYearLoss:Oe,fixedAssets:Oe}).optional()',
    'accounting:Ve.object({costOfSales:Oe,operatingExpenses:Oe,priorYearLoss:Oe,fixedAssets:Oe,taxable:Oe.optional(),net:Oe.optional()}).optional()')

# ---------------------------------------------------------------- 2) the report: card and row (screen and PDF)
rep('2 the model takes the loss',
    'function rQ(e,t,a={}){let i=BS(e,t),l=sW(e,i),n=a.comparison,',
    'function rQ(e,t,a={}){let i=BS(e,t),l=sW(e,i),n=a.comparison,$tax=a.tax&&Number.isFinite(a.tax.loss)?a.tax:null,')
rep('2 the note about the losses is not needed with the taxable result',
    't.accounting?.priorYearLoss&&s.push("Οι ζημίες προηγούμενου έτους δεν περιλαμβάνονται στο αποτέλεσμα περιόδου.")',
    't.accounting?.priorYearLoss&&!$tax&&s.push("Οι ζημίες προηγούμενου έτους δεν περιλαμβάνονται στο αποτέλεσμα περιόδου.")')
rep('2 the card',
    'ratioLabel:l.ratioLabel,ratio:qX(l.ratio),formula:"",',
    'ratioLabel:$tax?"Φορολογητέο αποτέλεσμα":l.ratioLabel,ratio:$tax?ea(Na(l.result-$tax.loss)):qX(l.ratio),formula:$tax?(Na(l.result-$tax.loss)<0?"Αποτέλεσμα":"Καθαρά κέρδη")+" μετά τον συμψηφισμό ζημιών προηγούμενου έτους":"",')
rep('2 the row of «ΠΑΓΙΑ»',
    'return{hNow:yl(e.from,e.to)||"Φέτος",',
    'return{loss:$tax?ea($tax.loss?-$tax.loss:0):"",hNow:yl(e.from,e.to)||"Φέτος",')
rep('2 the row in the PDF (only with the taxable result: else the PDF is drawn exactly as before)',
    'nt+=o("Εξοπλισμός — δεν βαραίνει εφάπαξ το αποτέλεσμα της περιόδου.",g,nt+2,7.8,{color:Yi.muted,max:w,lineHeight:10})+4,s=Math.max(v,nt)+10,',
    'nt+=o("Εξοπλισμός — δεν βαραίνει εφάπαξ το αποτέλεσμα της περιόδου.",g,nt+2,7.8,{color:Yi.muted,max:w,lineHeight:10})+4,e.fa.loss&&(nt+=4,o("Ζημιές προηγούμενου έτους",g,nt+2,9,{max:w*.6}),o(e.fa.loss,Po-Ba,nt+1,9.6,{font:l,align:"right"}),nt+=18,m(g,nt,w),nt+=6),s=Math.max(v,nt)+10,')
rep('2 the preview takes the loss',
    'function T$({data:e,details:t,periodNote:a,sourceWarnings:i,showDetails:l=!1,comparison:s}){let[c,r]=(0,Um.useState)(!1),[d,o]=(0,Um.useState)(""),[$ms,$msS]=(0,Um.useState)(!1),u=rQ(e,t,{periodNote:a,sourceWarnings:i,showDetails:l,comparison:s});',
    'function T$({data:e,details:t,periodNote:a,sourceWarnings:i,showDetails:l=!1,comparison:s,tax:$tax=null}){let[c,r]=(0,Um.useState)(!1),[d,o]=(0,Um.useState)(""),[$ms,$msS]=(0,Um.useState)(!1),u=rQ(e,t,{periodNote:a,sourceWarnings:i,showDetails:l,comparison:s,tax:$tax});')
rep('2 the row in the preview',
    '(0,at.jsx)("p",{style:{margin:"10px 0 0",fontSize:"12px",color:"#8e9593"},children:"Εξοπλισμός — δεν βαραίνει εφάπαξ το αποτέλεσμα της περιόδου."})',
    '(0,at.jsx)("p",{style:{margin:"10px 0 0",fontSize:"12px",color:"#8e9593"},children:"Εξοπλισμός — δεν βαραίνει εφάπαξ το αποτέλεσμα της περιόδου."}),u.fa.loss?(0,at.jsxs)("div",{className:"paper-loss",style:{display:"flex",justifyContent:"space-between",gap:"12px",margin:"12px 0 0",padding:"0 0 8px",borderBottom:"1px solid #d9dfe3",fontSize:"14px"},children:[(0,at.jsx)("span",{children:"Ζημιές προηγούμενου έτους"}),(0,at.jsx)("strong",{children:u.fa.loss})]}):null')

# ---------------------------------------------------------------- 3) where the loss comes from (readable code)
MODULE = r'''// ---------------------------------------------------------------- taxable result (V26): losses of the previous year
// «Φορολογητέο αποτέλεσμα» = result − losses of the previous year, only for a period from 01/01 of its year. The loss
// is used only when it is certain: last year's whole year in the database (its taxable result, when negative); the line
// «ΖΗΜΙΕΣ ΠΡΟΗΓΟΥΜΕΝΟΥ ΕΤΟΥΣ» of this year's file (a dash there means «not entered yet», not 0); what was typed before
// for this client and year (kept with the client); what is typed now. Different amounts: nothing is chosen.
function $txYear(from, to) {
  let y = String(from || "").slice(0, 4);
  return /^\d{4}$/.test(y) && from === `${y}-01-01` && String(to || "").slice(0, 4) === y && to >= from ? +y : 0;
}
var $txAuto = (from, to) => !!$txYear(from, to) && String(to).slice(5) === "11-30",
  $txR2 = (v) => Math.round(v * 100) / 100,
  $txSrcT = { db: "από το περσινό 12μηνο της βάσης", file: "από το φετινό λογιστικό αποτέλεσμα", stored: "όπως γράφτηκε πριν για τον πελάτη", manual: "όπως γράφτηκε στα «Περσινά στοιχεία»" };
// last year's whole year in the database: a record ending 31/12 of last year, from 01/01, or from a later day of that
// year when it was confirmed once for the client as the start of the business (it could also be a quarter)
function $txFromDb(recs, cl, y) {
  let to = `${y - 1}-12-31`, l = (recs || []).filter((r) => r.kind === "source" && !r.snapshot?.details?.monthly && r.to === to && String(r.from).slice(0, 4) === String(y - 1));
  if (!l.length) return null;
  let r = l.find((q) => q.from === `${y - 1}-01-01`) || (l.length === 1 ? l[0] : null);
  if (!r) return { err: `στη βάση υπάρχουν περισσότερες περσινές εγγραφές που τελειώνουν 31/12/${y - 1}` };
  let need = r.from !== `${y - 1}-01-01` && cl?.tax?.start?.[y - 1] !== r.from ? r.from : "",
    acc = r.snapshot?.details?.accounting, ck = (r.snapshot?.details?.checks || []).find((c) => c.label === "Αποτέλεσμα περιόδου / PDF"),
    net = Number.isFinite(acc?.net) ? acc.net : ck?.expected;
  if (!acc || !Number.isFinite(acc.priorYearLoss) || !Number.isFinite(net))
    return { err: `η περσινή εγγραφή ${$X(r.from)}–${$X(r.to)} δεν έχει τις γραμμές του λογιστικού αποτελέσματος που χρειάζονται (ανέβασε ξανά το περσινό λογιστικό αποτέλεσμα)` };
  let tax = $txR2(net - Math.abs(acc.priorYearLoss));
  if (Number.isFinite(acc.taxable) && Math.abs(acc.taxable - tax) > 0.02)
    return { err: `στην περσινή εγγραφή ${$X(r.from)}–${$X(r.to)} το «ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ» (${ea(acc.taxable)}) δεν συμφωνεί με αποτέλεσμα και ζημιές` };
  return { v: tax < 0 ? -tax : 0, from: r.from, need };
}
// this year's file: only a loss that is written there (0 or a dash: not entered yet)
function $txFromFile(acc) {
  if (!acc || !Number.isFinite(acc.priorYearLoss) || !acc.priorYearLoss) return null;
  let v = $txR2(Math.abs(acc.priorYearLoss));
  if (Number.isFinite(acc.taxable) && Number.isFinite(acc.net) && Math.abs(acc.net - v - acc.taxable) > 0.02)
    return { err: `στο φετινό αρχείο οι ζημιές προηγούμενου έτους (${ea(v)}) δεν συμφωνούν με το «ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ» (${ea(acc.taxable)})` };
  return { v };
}
function $txStored(cl, y) {
  let v = cl?.tax?.loss?.[y];
  return typeof v == "number" && Number.isFinite(v) && v >= 0 ? v : NaN;
}
// {v, src} certain; {miss, need} nothing certain (need: last year's record waits for the confirmation); {conflict}
function $txPick({ db, file, stored, manual }) {
  let errs = [db?.err, file?.err].filter(Boolean), c = [];
  if (Number.isFinite(manual)) return manual < 0 ? { bad: !0, errs } : { v: $txR2(manual), src: ["manual"], manual: !0, errs };
  db && Number.isFinite(db.v) && !db.need && c.push({ v: db.v, src: "db" });
  file && Number.isFinite(file.v) && c.push({ v: file.v, src: "file" });
  Number.isFinite(stored) && c.push({ v: stored, src: "stored" });
  if (!c.length) return { miss: !0, need: db && Number.isFinite(db.v) ? db.need : "", errs };
  if (new Set(c.map((x) => x.v.toFixed(2))).size > 1) return { conflict: c, errs };
  return { v: c[0].v, src: c.map((x) => x.src), errs };
}
function $txFor(cl, recs, acc, from, to) {
  let y = $txYear(from, to);
  return y ? $txPick({ db: cl ? $txFromDb(recs, cl, y) : null, file: $txFromFile(acc), stored: $txStored(cl, y), manual: NaN }) : { miss: !0, errs: ["η περίοδος δεν αρχίζει 01/01"] };
}
// why there is no certain loss («Χρειάζονται ακόμη» of the report; the list of «Μαζικές αναφορές»)
function $txWhy(r, batch) {
  let where = batch ? "Άνοιξε την περίοδο (κουμπί «Άνοιγμα») και γράψε" : "Γράψε", e = r?.errs?.length ? ` (${r.errs.join("· ")})` : "";
  if (!r) return "Φορολογητέο αποτέλεσμα: αναζήτηση των ζημιών προηγούμενου έτους στη βάση…";
  if (r.bad) return "Φορολογητέο αποτέλεσμα: οι ζημιές προηγούμενου έτους γράφονται ως θετικό ποσό (ή 0).";
  if (r.conflict)
    return `Φορολογητέο αποτέλεσμα: διαφορετικές ζημιές προηγούμενου έτους (${r.conflict.map((c) => `${ea(c.v)} ${$txSrcT[c.src]}`).join(", ")}). ${where} τη σωστή στα «Περσινά στοιχεία (χειροκίνητα)».${e}`;
  return `Φορολογητέο αποτέλεσμα: δεν βρέθηκαν με σιγουριά οι ζημιές προηγούμενου έτους${r.need ? ` (η περσινή εγγραφή της βάσης αρχίζει ${$X(r.need)}: χρειάζεται επιβεβαίωση ότι είναι όλη η χρονιά από την έναρξη)` : ""}. ${where} τες στα «Περσινά στοιχεία (χειροκίνητα)», 0 αν δεν υπάρχουν.${e}`;
}
function $txMsg(tx, r) {
  return !tx || tx.loading ? $txWhy(null) : tx.error ? `Φορολογητέο αποτέλεσμα: ${tx.error}.` : $txWhy(r, !1);
}
// kept with the client, for every PC: the loss typed for a year, the confirmed start of last year's record
async function $txSave(cid, y, patch) {
  await Hu(["clients"], "readwrite", async (tx) => {
    let st = tx.objectStore("clients"), c = await Ii(st.get(cid));
    if (!c) throw new Error("Ο πελάτης δεν βρέθηκε στη βάση.");
    let t = c.tax && typeof c.tax == "object" ? c.tax : {}, nt = { loss: { ...(t.loss || {}) }, start: { ...(t.start || {}) } };
    "loss" in patch && (nt.loss[y] = patch.loss);
    "start" in patch && (nt.start[y - 1] = patch.start);
    await Ii(st.put({ ...c, tax: nt }));
  });
}
// the report being prepared: its client in the database, last year's whole year there, what was typed before. Looked
// up again for every file or period opened (sig) and after every save (tick); meanwhile the last answer for the same
// report stays, so the report on the screen does not change back and forth
function $useTax(y, data, rec, sig, tick) {
  let base = y ? [y, data.taxId || "", data.client || "", rec?.clientId || "", sig || ""].join("|") : "", key = base && `${base}|${tick}`, [st, setSt] = $mr.useState(null);
  $mr.useEffect(() => {
    if (!key) return;
    let live = !0;
    (async () => {
      let cs = await nW(),
        cl = (rec?.clientId && cs.find((c) => c.id === rec.clientId)) || (/^\d{9}$/.test(data.taxId || "") ? cs.find((c) => c.taxId === data.taxId) : null) || null,
        recs = cl ? await RS(cl.id) : [];
      live && setSt({ key, base, cid: cl?.id || "", db: cl ? $txFromDb(recs, cl, y) : null, stored: $txStored(cl, y) });
    })().catch((er) => live && setSt({ key, base, error: `η βάση δεν διαβάστηκε (${er.message})` }));
    return () => { live = !1; };
  }, [key]);
  return !key ? null : st && (st.key === key || (st.base === base && !st.error)) ? st : { key, loading: !0 };
}
// under the checkbox: where the loss came from, and last year's record that waits for the one confirmation
function $TaxNote({ tx, res, result, year, onSaved }) {
  let [busy, setBusy] = $mr.useState(!1), [err, setErr] = $mr.useState("");
  if (!tx || tx.loading || tx.error) return null;
  let ok = res && Number.isFinite(res.v), db = tx.db, ask = !!(db && db.need && Number.isFinite(db.v) && tx.cid && !(ok && res.manual));
  async function confirm() {
    setBusy(!0), setErr("");
    try { await $txSave(tx.cid, year, { start: db.need }), onSaved(); } catch (er) { setErr(`Δεν αποθηκεύτηκε: ${er.message}`); } finally { setBusy(!1); }
  }
  return $mj.jsxs("div", { className: "tax-note", children: [
    ok ? $mj.jsx("p", { className: "field-note", role: "status", children: `Ζημιές προηγούμενου έτους: ${ea(res.v)} (${res.src.map((s) => $txSrcT[s]).join(", ")}) · Φορολογητέο αποτέλεσμα: ${ea(Na(result - res.v))}` }) : null,
    ask ? $mj.jsxs("div", { className: "tax-ask", style: { display: "flex", flexWrap: "wrap", alignItems: "center", gap: "8px 12px" }, children: [
      $mj.jsx("p", { className: "field-note", style: { margin: 0 }, children: `Στη βάση η περσινή εγγραφή είναι ${$X(db.need)}–31/12/${year - 1}: αν είναι όλη η χρονιά από την έναρξη της επιχείρησης (και όχι π.χ. τρίμηνο), οι ζημιές της είναι ${ea(db.v)}.` }),
      $mj.jsx(aa, { variant: "outline", size: "sm", className: "tax-confirm", disabled: busy, onClick: confirm, children: "Ναι, είναι όλη η χρονιά" }),
    ] }) : null,
    err ? $mj.jsx("p", { className: "inline-error", role: "alert", children: err }) : null,
  ] });
}
'''
rep('3 the module', 'function $pvBuild(q,l,a){', MODULE + 'function $pvBuild(q,l,a){')

# ---------------------------------------------------------------- 4) «Αναφορά»: the checkbox, the field, the report
rep('4 state',
    '[$pv,$pvSet]=(0,Qe.useState)(null),',
    '[$pv,$pvSet]=(0,Qe.useState)(null),[$txU,$txUS]=(0,Qe.useState)(null),[$txM,$txMS]=(0,Qe.useState)(null),[$txN,$txNS]=(0,Qe.useState)(0),')
rep('4 the loss of this report',
    'let $pb=$pvBuild($pv,l,a),',
    'let $txY=$txYear(l.from,l.to),$txKp=`${a?.signature||""}|${l.from}|${l.to}`,$txUser=$txU&&$txU.k===$txKp?$txU.v:null,$txOn=!!$txY&&($txUser??$txAuto(l.from,l.to)),$txKm=`${a?.signature||""}|${$txY}`,$txManual=$txM&&$txM.k===$txKm?$txM.v:NaN,$tx=$useTax($txOn?$txY:0,l,j,a?.signature,$txN),$txR=$txOn&&$tx&&!$tx.loading&&!$tx.error?$txPick({db:$tx.db,file:$txFromFile(a?.details?.accounting),stored:$tx.stored,manual:$txManual}):null,$txLoss=$txR&&Number.isFinite($txR.v)?$txR.v:NaN;let $pb=$pvBuild($pv,l,a),')
rep('4 no report without a certain loss',
    'ie.push("Περσινά στοιχεία: έλεγξε τις ημερομηνίες της περσινής περιόδου."));',
    'ie.push("Περσινά στοιχεία: έλεγξε τις ημερομηνίες της περσινής περιόδου."));$txOn&&!Number.isFinite($txLoss)&&ie.push($txMsg($tx,$txR));')
rep('4 the checkbox next to «Έλεγξα…», and where the loss came from',
    '(0,ut.jsxs)("label",{className:"check confirm",children:[(0,ut.jsx)(rW,{checked:V,disabled:!!ie.length||h,onCheckedChange:ft=>{g(ft===!0),ft!==!0&&F(!1)}}),(0,ut.jsx)("span",{children:"Έλεγξα την επιχείρηση, την περίοδο και τα ποσά."})]})',
    '(0,ut.jsxs)("div",{className:"confirm-row",style:{display:"flex",flexWrap:"wrap",alignItems:"center",columnGap:"28px",rowGap:"8px"},children:[(0,ut.jsxs)("label",{className:"check confirm",children:[(0,ut.jsx)(rW,{checked:V,disabled:!!ie.length||h,onCheckedChange:ft=>{g(ft===!0),ft!==!0&&F(!1)}}),(0,ut.jsx)("span",{children:"Έλεγξα την επιχείρηση, την περίοδο και τα ποσά."})]}),$txY?(0,ut.jsxs)("label",{className:"check tax-check",children:[(0,ut.jsx)(rW,{checked:$txOn,disabled:h,onCheckedChange:ft=>{$txUS({k:$txKp,v:ft===!0}),Ce()}}),(0,ut.jsx)("span",{children:"Φορολογητέο αποτέλεσμα"})]}):null]}),$txOn?(0,ut.jsx)($TaxNote,{tx:$tx,res:$txR,result:$t.result,year:$txY,onSaved:()=>$txNS(x=>x+1)}):null')
rep('4 «Περσινά στοιχεία» open by themselves when the loss must be typed',
    '(0,ut.jsxs)(bZ,{className:"optional-section prev-manual",defaultOpen:!!$pb?.any,children:',
    '(0,ut.jsxs)(bZ,{className:"optional-section prev-manual",defaultOpen:!!$pb?.any||$txOn&&!Number.isFinite($txLoss),children:')
rep('4 the field «Ζημιές προηγούμενου έτους»',
    '(0,ut.jsx)(AZ,{className:"disclosure-content",children:$fp?',
    '(0,ut.jsxs)(AZ,{className:"disclosure-content",children:[$txOn?(0,ut.jsx)("div",{className:"tax-loss",children:(0,ut.jsx)(S$,{field:"adjustments",label:"Ζημιές προηγούμενου έτους",value:$txManual,hint:Number.isFinite($txLoss)&&!$txR?.manual?`Βρέθηκαν ${ea($txLoss)} (${$txR.src.map(s=>$txSrcT[s]).join(", ")}). Γράψε ποσό μόνο για να το αλλάξεις.`:"Για το φορολογητέο αποτέλεσμα: θετικό ποσό, 0 αν δεν υπάρχουν. Κρατιέται για τον πελάτη και τη χρονιά.",onChange:ft=>{$txMS({k:$txKm,v:ft}),Ce()}},$txKm)}):null,$fp?')
rep('4 (end of the field block)',
    '$pb?.any?(0,ut.jsx)(aa,{className:"prev-manual-clear",variant:"outline",size:"sm",onClick:()=>{$pvSet(null),Ce()},children:"Καθαρισμός περσινών"}):null]})})]}),',
    '$pb?.any?(0,ut.jsx)(aa,{className:"prev-manual-clear",variant:"outline",size:"sm",onClick:()=>{$pvSet(null),Ce()},children:"Καθαρισμός περσινών"}):null]})]})]}),')
rep('4 the typed loss is kept for the client and the year when the report is made',
    'Ll=(0,Qe.useCallback)(()=>{sa&&(F(!0),window.setTimeout(()=>document.getElementById("final-report")?.scrollIntoView({behavior:"smooth"}),50))},[sa]);',
    'Ll=(0,Qe.useCallback)(()=>{sa&&($txOn&&$txR?.manual&&$tx?.cid&&$txSave($tx.cid,$txY,{loss:$txLoss}).then(()=>$txNS(x=>x+1),er=>console.warn("Οικονομικό Report: ζημιές προηγούμενου έτους",er)),F(!0),window.setTimeout(()=>document.getElementById("final-report")?.scrollIntoView({behavior:"smooth"}),50))},[sa,$txOn,$txR,$tx,$txY,$txLoss]);')
rep('4 the report gets the loss',
    '(0,ut.jsx)(T$,{data:l,details:a.details,periodNote:Ft,sourceWarnings:a.warnings,showDetails:nt,comparison:km})',
    '(0,ut.jsx)(T$,{data:l,details:a.details,periodNote:Ft,sourceWarnings:a.warnings,showDetails:nt,comparison:km,tax:$txOn&&Number.isFinite($txLoss)?{loss:$txLoss}:null})')

# ---------------------------------------------------------------- 5) «Μαζικές αναφορές» and their emails
rep('5 the choice of «Μαζικές αναφορές»',
    '[$hr,$hrS]=(0,Ua.useState)(null),',
    '[$hr,$hrS]=(0,Ua.useState)(null),[$btx,$btxS]=(0,Ua.useState)("auto"),')
rep('5 the select above the buttons',
    '(0,Wt.jsxs)("div",{className:"batch-actions",children:[(0,Wt.jsx)(aa,{className:"batch-run",',
    '(0,Wt.jsxs)("label",{className:"field batch-tax",style:{maxWidth:"420px",marginBottom:"12px"},children:[(0,Wt.jsx)("span",{children:"Φορολογητέο αποτέλεσμα"}),(0,Wt.jsxs)(gc,{value:$btx,disabled:X,onChange:mt=>$btxS(mt.target.value),children:[(0,Wt.jsx)(Di,{value:"auto",children:"Μόνο στα 11μηνα (01/01–30/11)"}),(0,Wt.jsx)(Di,{value:"all",children:"Σε κάθε περίοδο από 01/01"}),(0,Wt.jsx)(Di,{value:"no",children:"Όχι"})]})]}),(0,Wt.jsxs)("div",{className:"batch-actions",children:[(0,Wt.jsx)(aa,{className:"batch-run",')
rep('5 each report with its loss, or listed without a report',
    'let cp=rs.comparison,rq=rQ(dd,rs.parsed.details,{periodNote:"",sourceWarnings:rs.parsed.warnings,showDetails:!1,comparison:{...cp,current:{...dd},currentCost:Math.abs(dd.expenses-cp.current.expenses)<.005?cp.currentCost:null}}),hf="";',
    'let cp=rs.comparison,$to=$btx==="all"?!!$txYear(pd.from,pd.to):$btx==="auto"&&$txAuto(pd.from,pd.to),$tr=$to?$txFor(cl,recs,rs.parsed.details.accounting,pd.from,pd.to):null;if($to&&!Number.isFinite($tr.v)){rp.push({client:nm,taxId:tx,ok:!1,message:$txWhy($tr,!0),open:mk()});continue}let rq=rQ(dd,rs.parsed.details,{periodNote:"",sourceWarnings:rs.parsed.warnings,showDetails:!1,comparison:{...cp,current:{...dd},currentCost:Math.abs(dd.expenses-cp.current.expenses)<.005?cp.currentCost:null},tax:$to?{loss:$tr.v}:null}),hf="";')
rep('5 the email of «Μαζικές αναφορές» knows it',
    'rp.push({client:nm,taxId:tx,ok:!0,message:`${rq.period} · ${st}`,open:mk(),mail:{cid,pf:pd.from,pt:pd.to,dates:rq.dates,period:rq.period}})',
    'rp.push({client:nm,taxId:tx,ok:!0,message:`${rq.period} · ${st}${$to?` · φορολογητέο αποτέλεσμα (ζημιές προηγούμενου έτους ${ea($tr.v)})`:""}`,open:mk(),mail:{cid,pf:pd.from,pt:pd.to,dates:rq.dates,period:rq.period,tax:$to}})')
rep('5 the report rebuilt for the email, the same way',
    '''async function $mClientReport(cid, from, to) {
  let cl = (await nW()).find((q) => q.id === cid);
  if (!cl) throw new Error("Ο πελάτης δεν υπάρχει πια στη βάση.");
  let rs = ZQ(await RS(cid), cl, from, to), dd = rs.parsed.data, mi = ip(dd);
  if (mi.length) throw new Error(mi.join(" "));
  let cp = rs.comparison, cmp = { ...cp, current: { ...dd }, currentCost: Math.abs(dd.expenses - cp.current.expenses) < 0.005 ? cp.currentCost : null };
  let rq = rQ(dd, rs.parsed.details, { periodNote: "", sourceWarnings: rs.parsed.warnings, showDetails: !1, comparison: cmp });''',
    '''async function $mClientReport(cid, from, to, tax) {
  let cl = (await nW()).find((q) => q.id === cid);
  if (!cl) throw new Error("Ο πελάτης δεν υπάρχει πια στη βάση.");
  let recs = await RS(cid), rs = ZQ(recs, cl, from, to), dd = rs.parsed.data, mi = ip(dd);
  if (mi.length) throw new Error(mi.join(" "));
  let cp = rs.comparison, cmp = { ...cp, current: { ...dd }, currentCost: Math.abs(dd.expenses - cp.current.expenses) < 0.005 ? cp.currentCost : null };
  // with «Φορολογητέο αποτέλεσμα» when «Μαζικές αναφορές» made it so, with the loss found the same way
  let tr = tax ? $txFor(cl, recs, rs.parsed.details.accounting, from, to) : null;
  if (tax && !Number.isFinite(tr.v)) throw new Error($txWhy(tr, !0));
  let rq = rQ(dd, rs.parsed.details, { periodNote: "", sourceWarnings: rs.parsed.warnings, showDetails: !1, comparison: cmp, tax: tax ? { loss: tr.v } : null });''')
rep('5 sending',
    'let { rq, vars: v } = await $mClientReport(r.cid, r.pf, r.pt);',
    'let { rq, vars: v } = await $mClientReport(r.cid, r.pf, r.pt, r.tax);')
rep('5 preview of a message',
    'try { let { vars } = await $mClientReport(r.cid, r.pf, r.pt); upd(i, { vars }); }',
    'try { let { vars } = await $mClientReport(r.cid, r.pf, r.pt, r.tax); upd(i, { vars }); }')

# ---------------------------------------------------------------- 6) «Οδηγίες»
rep('6 help',
    '(0,Ta.jsxs)("p",{children:[(0,Ta.jsx)("strong",{children:"Βάση."})',
    '(0,Ta.jsxs)("p",{children:[(0,Ta.jsx)("strong",{children:"Φορολογητέο αποτέλεσμα."})," Σε περίοδο από 01/01 (μόνο του στο 11μηνο), το «Φορολογητέο αποτέλεσμα» δίπλα στο «Έλεγξα την επιχείρηση…» βάζει στην αναφορά τα καθαρά κέρδη μετά τον συμψηφισμό των ζημιών προηγούμενου έτους, στη θέση του μικτού κέρδους. Οι ζημιές βρίσκονται μόνες τους από το περσινό 12μηνο της βάσης (το περσινό φορολογητέο, αν είναι αρνητικό) ή από τη γραμμή «ΖΗΜΙΕΣ ΠΡΟΗΓΟΥΜΕΝΟΥ ΕΤΟΥΣ» του φετινού αρχείου· αλλιώς γράφονται στα «Περσινά στοιχεία (χειροκίνητα)» και κρατιούνται για τον πελάτη και τη χρονιά. Αν διαφωνούν, η αναφορά δεν βγαίνει μέχρι να γραφτεί η σωστή. Στις «Μαζικές αναφορές» όποιος δεν έχει σίγουρο ποσό μένει στη λίστα με τα προς έλεγχο."]}),(0,Ta.jsxs)("p",{children:[(0,Ta.jsx)("strong",{children:"Βάση."})')

open(out, 'w', encoding='utf-8').write(html)
print(len(done), 'changes')
