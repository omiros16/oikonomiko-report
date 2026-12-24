"""V27 from V26: only bug fixes, from the audit of V26 (December 2026). Exact replacements in the HTML, each must be
found exactly once; the names this script adds must not exist yet. Helper 8 does not change.
usage: python3 -I scripts/v27_patch.py "app/Oikonomiko_Report V26.html" "app/Oikonomiko_Report V27.html"
"""
import sys

src, out = sys.argv[1:3]
html = open(src, encoding='utf-8').read()
done = []
NEW = ['$sameAfm', '$startOk', '$ak', '$akS', '$akYes', '$txSeq', '$txSeqS', '$taxClean', '$taxMerge', '$poSplit', '$shHeld',
       '$shHeldSet', '$shSolo', '$shClean', '$shTidy', '$shHeal', '$shOrphans', '$SH_HELD', '$SH_WRITE', '$mQEnd',
       '$mQSeen', '$srcOf', 'dbEdit', '$pay0', 'start-ask']
for n in NEW:
    assert n not in html, f'{n} exists already in {src}'


def rep(name, old, new):
    global html
    c = html.count(old)
    assert c == 1, f'{name}: found {c} times, expected 1: {old[:90]!r}'
    html = html.replace(old, new)
    done.append(name)


# ================================================================ the loss of the previous year
# 1) the loss was looked up once for a record: a corrected last year was not seen until the page was loaded again.
#    Looked up again when the record is opened again, when «Αναφορά» is shown again, and when the database changes
rep('1 looked up again', '$tx=$useTax($txOn?$txY:0,l,j,a?.signature,$txN)', '$tx=$useTax($txOn?$txY:0,l,j,`${a?.signature}|${$txSeq}`,`${$txN}.${O}`)')
rep('1 states', '[$txN,$txNS]=(0,Qe.useState)(0),', '[$txN,$txNS]=(0,Qe.useState)(0),[$txSeq,$txSeqS]=(0,Qe.useState)(0),[$ak,$akS]=(0,Qe.useState)(null),')
rep('1 «Αναφορά» shown again', 'value:_,onValueChange:it,className:"workspace-tabs"', 'value:_,onValueChange:ft=>{it(ft),ft==="report"&&$txNS(q=>q+1)},className:"workspace-tabs"')
# the comparison taken from the database too: replaced or deleted there since, it is taken again
rep('1 the database changed',
    '(0,Qe.useEffect)(()=>{let ft=document.modelContext;',
    '''(0,Qe.useEffect)(()=>{let f0=()=>$txNS(q=>q+1);return window.addEventListener("oikonomiko-db-changed",f0),()=>window.removeEventListener("oikonomiko-db-changed",f0)},[]),(0,Qe.useEffect)(()=>{let k=T&&T.$srcOf;if(!k)return;let live=!0;return Promise.all([nW(),RS(k.cid)]).then(([cs,rs])=>{let r=rs.find(q=>q.id===k.cur),q0=rs.find(q=>q.id===k.id);if(!live||!r||q0&&q0.revision===k.rev)return;let pp=$openPrev(r,rs,cs.find(q=>q.id===k.cid));x(T0=>T0&&T0.$srcOf===k?pp&&!pp.ask?{...pp.cmp,current:T0.current,currentCost:T0.currentCost}:void 0:T0),$akS(pp&&pp.ask?{cmp:pp.cmp,note:pp.note,from:pp.ask,cid:k.cid}:null),$cwS(pp&&!pp.ask?pp.note:"")}).catch(()=>{}),()=>{live=!1}},[$txN,O]),(0,Qe.useEffect)(()=>{let ft=document.modelContext;''')

# 2) a slow save of the file uploaded before put its client (and its losses) into the report opened meanwhile. What
#    could not be saved is still said, also when another report is on the screen by then
rep('2 a report opened from the database', 'function jm(ft,$rs){let ye=ft.snapshot,$pp=$openPrev(ft,$rs);i(JO(ye,ft.id)),',
    'function jm(ft,$rs,$cl){++$autoSeq;let ye=ft.snapshot,$pp=$openPrev(ft,$rs,$cl);$txSeqS(q=>q+1),tt(""),$akS($pp&&$pp.ask?{cmp:$pp.cmp,note:$pp.note,from:$pp.ask,cid:ft.clientId}:null),i(JO(ye,ft.id)),')
rep('2 a report opened from «Μαζικές»', 'function Om(ft,ye,$e){i(ft),n(ft.data),',
    'function Om(ft,ye,$e,$k,$n){++$autoSeq,$txSeqS(q=>q+1),tt(""),$akS($k||null),$cwS($n||""),i(ft),n(ft.data),')
rep('2 a file uploaded', 'i(Va),n(Va.data),c(ft),et(null),st("source"),Zt(void 0),x(void 0),$cwS(""),', 'i(Va),n(Va.data),c(ft),et(null),st("source"),Zt(void 0),x(void 0),$cwS(""),$akS(null),$txSeqS(q=>q+1),')
rep('2 the save that ended late', 'if(sq!==$autoSeq)return;r0&&($autoRec=',
    'if(sq!==$autoSeq){ok.length&&U(q=>q+1),no.length&&L(g=>[g,...no].filter(Boolean).join(" "));return}r0&&($autoRec=')
rep('2 what was not saved', 'L(no.join(" ")),it0.length===1&&r1&&await $autoPrev(sq,r1,it0[0].p)', 'L(g=>[g,...no].filter(Boolean).join(" ")),(it0.length===1||pv)&&r1&&await $autoPrev(sq,r1,it0[0].p,pv)')
rep('2 the client of the ΑΦΜ on the screen',
    'cl = (rec?.clientId && cs.find((c) => c.id === rec.clientId)) ||',
    'cl = (rec?.clientId && cs.find((c) => c.id === rec.clientId && $sameAfm(c.taxId, data.taxId))) ||')

# 3) last year's record corrected by hand: its result as corrected, not the one of the file
rep('3 the corrected result',
    '''  let tax = $txR2(net - Math.abs(acc.priorYearLoss));
  if (Number.isFinite(acc.taxable) && Math.abs(acc.taxable - tax) > 0.02)''',
    '''  // corrected by hand after it was read: the result of the corrected amounts
  let base = r.snapshot.details.baseline, was = base ? Hr(base).result : ck?.actual, now = Hr(r.snapshot.data).result,
    edit = Math.abs(now - (Number.isFinite(was) ? was : net)) > 0.005;
  if (Number.isFinite(was) && !Number.isFinite(now)) return { err: `η περσινή εγγραφή ${$X(r.from)}–${$X(r.to)} έχει κενά ποσά` };
  let tax = $txR2((edit ? now : net) - Math.abs(acc.priorYearLoss));
  if (!edit && Number.isFinite(acc.taxable) && Math.abs(acc.taxable - tax) > 0.02)''')
rep('3 returned', '  return { v: tax < 0 ? -tax : 0, from: r.from, need };', '  return { v: tax < 0 ? -tax : 0, from: r.from, need, edit };')
rep('3 said on the screen', '  $txSrcT = {', '  $txSrcT = {\n    dbEdit: "από το περσινό 12μηνο της βάσης, με τις διορθώσεις που έγιναν εκεί",')

# 10) the amount typed after «different amounts» is the answer: kept together with the amounts it was chosen over, so
#     it is asked again only if another amount appears later
rep('10 the pick',
    'function $txPick({ db, file, stored, manual }) {', 'function $txPick({ db, file, stored, over, manual }) {')
rep('10 the typed amount wins over what was known then',
    '''  db && Number.isFinite(db.v) && !db.need && c.push({ v: db.v, src: "db" });
  file && Number.isFinite(file.v) && c.push({ v: file.v, src: "file" });''',
    '''  db && Number.isFinite(db.v) && !db.need && c.push({ v: db.v, src: db.edit ? "dbEdit" : "db" });
  file && Number.isFinite(file.v) && c.push({ v: file.v, src: "file" });
  if (Number.isFinite(stored)) {
    let ok = new Set([stored.toFixed(2), ...(Array.isArray(over) ? over : [])]);
    if (c.every((x) => ok.has(x.v.toFixed(2)))) return { v: stored, src: [...c.filter((x) => x.v.toFixed(2) === stored.toFixed(2)).map((x) => x.src), "stored"], errs };
  }''')
rep('10 for «Μαζικές» and emails', 'stored: $txStored(cl, y), manual: NaN })', 'stored: $txStored(cl, y), over: cl?.tax?.over?.[y], manual: NaN })')
rep('10 for the report', 'stored: $txStored(cl, y) });', 'stored: $txStored(cl, y), over: cl?.tax?.over?.[y] });')
rep('10 for the report, passed on', 'stored:$tx.stored,manual:$txManual})', 'stored:$tx.stored,over:$tx.over,manual:$txManual})')
rep('10 kept', '$txSave($tx.cid,$txY,{loss:$txLoss})', '$txSave($tx.cid,$txY,{loss:$txLoss,over:[$tx.db?.v,$txFromFile(a?.details?.accounting)?.v].filter(Number.isFinite).map(q=>q.toFixed(2))})')
rep('10 saved', 'nt = { loss: { ...(t.loss || {}) }, start: { ...(t.start || {}) } };', 'nt = { ...t, loss: { ...(t.loss || {}) }, start: { ...(t.start || {}) }, over: { ...(t.over || {}) } };')
rep('10 saved with the loss', '''    "loss" in patch && (nt.loss[y] = patch.loss);
    "start" in patch''', '''    "loss" in patch && ((nt.loss[y] = patch.loss), (nt.over[y] = patch.over || []));
    "start" in patch''')

# ================================================================ the comparison with last year
# 4) last year's only period begins later (e.g. 01/10–31/12): it may be a quarter. «Η επιχείρηση ξεκίνησε στις…» and a
#    comparison only when that was confirmed once for the client (the same answer as for the losses), or when it begins
#    on another day than the 1st of a month and nothing older is in the database
rep('4 rule and small helpers', 'function $openPrev(r,rs){if(!r||', '''// the same ΑΦΜ, or one of them is not written
function $sameAfm(p,q){return!p||!q||p===q}
// may a period that begins later than its year be taken as the start of the business?
function $startOk(from,rs,cl){return cl?.tax?.start?.[from.slice(0,4)]===from||from.slice(8)!=="01"&&!(rs||[]).some(q=>q.kind==="source"&&q.from<from)}
function $openPrev(r,rs,cl){if(!r||''')
rep('4 opened from the database',
    'previousFixedAssets:Number.isFinite(P0.details?.accounting?.fixedAssets)?P0.details.accounting.fixedAssets:null},note:Number.isFinite(P0.data.payroll)?"":`Στο ${q.sourceName} δεν',
    'previousFixedAssets:Number.isFinite(P0.details?.accounting?.fixedAssets)?P0.details.accounting.fixedAssets:null,$srcOf:{id:q.id,rev:q.revision,cur:r.id,cid:r.clientId}},ask:md(pd.from)>md(C.from)&&!$startOk(pd.from,rs.filter(z=>z.clientId===r.clientId),cl)?pd.from:"",note:Number.isFinite(P0.data.payroll)?"":`Στο ${q.sourceName} δεν')
rep('4 opened: shown only when certain', 'x($pp?$pp.cmp:ye.comparison),$cwS($pp?$pp.note:""),', 'x($pp&&!$pp.ask?$pp.cmp:$pp&&ye.comparison?.previousFrom===$pp.ask?void 0:ye.comparison),$cwS($pp&&!$pp.ask?$pp.note:""),')
rep('4 the client goes with the record', 'onClick:()=>t(mt,o),children:"Άνοιγμα"', 'onClick:()=>t(mt,o,R),children:"Άνοιγμα"')
rep('4 found after an upload', 'async function $autoPrev(sq,rc,p){let rs=await RS(rc.clientId).catch(()=>null);if(',
    'async function $autoPrev(sq,rc,p,keep){let rs=await RS(rc.clientId).catch(()=>null),cl=(await nW().catch(()=>[])).find(q=>q.id===rc.clientId);if(')
rep('4 asked after an upload', 'let pp=$openPrev(r2,rs);if(pp){let cc=p.details?.accounting?.costOfSales;x(T0=>T0===void 0?{...pp.cmp,current:{...p.data},currentCost:Number.isFinite(cc)?cc:null}:T0),pp.note&&$cwS(pp.note);return}',
    'let pp=$openPrev(r2,rs,cl);if(pp){let cc=p.details?.accounting?.costOfSales,c1={...pp.cmp,current:{...p.data},currentCost:Number.isFinite(cc)?cc:null};pp.ask?($akS({cmp:c1,note:pp.note,from:pp.ask,cid:rc.clientId}),$cwS("")):(x(T0=>T0===void 0?c1:T0),(pp.note||keep)&&$cwS(pp.note));return}if(keep)return;')
rep('4 two files together: the comparison', '''pc=P0.details?.accounting?.costOfSales;x({from:Vc.data.from,''', '''pc=P0.details?.accounting?.costOfSales,c1={from:Vc.data.from,''')
rep('4 two files together: asked',
    '''previousSource:pf.name,previousFixedAssets:Number.isFinite(P0.details?.accounting?.fixedAssets)?P0.details.accounting.fixedAssets:null});Number.isFinite(P0.data.payroll)||$cwS(`Στο ${pf.name} δεν βρέθηκε μισθοδοσία· στη σύγκριση λογίστηκε 0.`)}''',
    '''previousSource:pf.name,previousFixedAssets:Number.isFinite(P0.details?.accounting?.fixedAssets)?P0.details.accounting.fixedAssets:null},n1=Number.isFinite(P0.data.payroll)?"":`Στο ${pf.name} δεν βρέθηκε μισθοδοσία· στη σύγκριση λογίστηκε 0.`;if(md(pd.from)>md(C0.data.from)&&!$startOk(pd.from)){let sq=$autoSeq,fa=C0.data.taxId||P0.data.taxId;$akS({cmp:c1,note:n1,from:pd.from,cid:""}),fa&&nW().then(cs=>{let cl=cs.find(q=>q.taxId===fa);cl&&sq===$autoSeq&&($startOk(pd.from,[],cl)?($akS(null),x(c1),n1&&$cwS(n1)):$akS(k=>k&&{...k,cid:cl.id}))}).catch(()=>{});return}x(c1),n1&&$cwS(n1)}''')
rep('4 the answer', 'function Om(ft,ye,$e,$k,$n){', '''async function $akYes(){let k=$ak;if(!k)return;x(k.cmp),$cwS(k.note||""),$akS(null),Ce();try{let sq=$autoSeq;k.cid||await $autoP;let cid=k.cid||sq===$autoSeq&&$autoRec&&$autoRec.sq===sq&&$autoRec.rc.clientId;cid&&(await $txSave(cid,+k.cmp.from.slice(0,4),{start:k.from}),$txNS(q=>q+1))}catch(er){L(`Η ημερομηνία έναρξης δεν αποθηκεύτηκε (${er.message}). Η αναφορά βγαίνει με τη σύγκριση, αλλά θα ξαναρωτηθεί.`)}}function Om(ft,ye,$e,$k,$n){''')
rep('4 the question',
    'children:$cw}):null,r?(0,ut.jsxs)("div",{className:"progress",',
    'children:$cw}):null,$ak&&$ak.cmp.from===l.from&&$ak.cmp.to===l.to&&!$fp&&!$pb?.cmp?(0,ut.jsxs)("div",{className:"start-ask",style:{marginTop:"6px"},children:[(0,ut.jsx)("small",{role:"status",style:{display:"block",marginBottom:"6px",color:"#9a3b1f",fontWeight:600},children:`Χωρίς σύγκριση: πέρυσι υπάρχει μόνο η περίοδος ${$X($ak.cmp.previousFrom)}–${$X($ak.cmp.previousTo)}. Αν η επιχείρηση ξεκίνησε στις ${$X($ak.from)} (και δεν είναι π.χ. τρίμηνο), πάτησε το κουμπί για να μπει η σύγκριση.`}),(0,ut.jsx)(aa,{variant:"outline",size:"sm",disabled:h,onClick:$akYes,children:`Ναι, ξεκίνησε στις ${$X($ak.from)}`})]}):null,r?(0,ut.jsxs)("div",{className:"progress",')
rep('4 the same answer given for the losses', 'year:$txY,onSaved:()=>$txNS(x=>x+1)})', 'year:$txY,onSaved:()=>{$txNS(q=>q+1),$ak&&$ak.from===$tx.db?.need&&(x($ak.cmp),$cwS($ak.note||""),$akS(null),Ce())}})')
rep('4 «Μαζικές»: a later period, if there is one',
    '''function $prevStart(e,t,n,s){try{if(uQ(e,t,n,s).found)return n}catch{return n}let r=e.filter(''',
    '''function $prevStart(e,t,n,s){try{if(uQ(e,t,n,s).found)return""}catch{return""}let r=e.filter(''')
rep('4 «Μαζικές»: the oldest one', 'q.from.slice(0,4)===n.slice(0,4));return r.length===1?r[0].from:n}', 'q.from.slice(0,4)===n.slice(0,4));return r.map(q=>q.from).sort()[0]||""}')
rep('4 «Μαζικές»: used only when certain', 'function ZQ(e,t,a,i){vS(a,i);', 'function ZQ(e,t,a,i,$n0){vS(a,i);')
rep('4 «Μαζικές»: chosen', 'let s=dQ(i),n=$prevStart(e,t,dQ(a),s),c=',
    'let s=dQ(i),$lt=$n0||$prevStart(e,t,dQ(a),s),$ask=$lt&&!$n0&&!$startOk($lt,e.filter(q=>q.clientId===t.id),t)?$lt:"",n=$lt&&!$ask?$lt:dQ(a),c=')
rep('4 «Μαζικές»: opened', 'let r3=ZQ(await RS(cid),c3,pd.from,pd.to);a(r3.parsed,r3.comparison,cid)',
    'let l3=await RS(cid),r3=ZQ(l3,c3,pd.from,pd.to),k3=r3.ask?ZQ(l3,c3,pd.from,pd.to,r3.ask):null;a(r3.parsed,r3.comparison,cid,k3&&{cmp:k3.comparison,note:k3.$pay0,from:r3.ask,cid},r3.$pay0)')
rep('4 «Μαζικές»: said', 'st=py.length?`χωρίς σύγκριση· τα περσινά', 'st=rs.ask?`χωρίς σύγκριση· πέρυσι υπάρχει μόνο ${$X(rs.ask)}–${$X(cp.previousTo)}: αν τότε ξεκίνησε η επιχείρηση, πάτησε «Άνοιγμα» και επιβεβαίωσέ το`:py.length?`χωρίς σύγκριση· τα περσινά')

# 11) the client's name or a missing ΑΦΜ written on the screen, or the period changed and put back, lost the comparison
SAME = 'T.from===l.from&&T.to===l.to&&T.current.taxId===l.taxId&&T.current.client===l.client'
rep('11 name and ΑΦΜ', '$fp=!!(T&&T.previous&&' + SAME + ')', '$fp=!!(T&&T.previous&&T.from===l.from&&T.to===l.to&&$sameAfm(T.current.taxId,l.taxId))')
rep('11 name and ΑΦΜ in the report', 'let km=T&&' + SAME + '?', 'let km=T&&T.from===l.from&&T.to===l.to&&$sameAfm(T.current.taxId,l.taxId)?')
rep('11 another period: hidden, not lost', 'if(ye===l[ft])return;x(void 0),rt("");', 'if(ye===l[ft])return;rt("");')
rep('11 another choice of months: hidden, not lost', '$e&&(x(void 0),rt(""),N(ft),', '$e&&(rt(""),N(ft),')

# 12) this year's 11 months with last year's whole year: last year's 11 months are looked for in the database too
rep('12 two files of different periods', '$auto([{f:cf,p:Vc},{f:pf,p:P0}]);', '$auto([{f:cf,p:Vc},{f:pf,p:P0}],afm&&!per);')
rep('12 looked for', 'function $auto(it0){let sq=++$autoSeq;', 'function $auto(it0,pv){let sq=++$autoSeq;')

# 14) last year's file without payroll: 0 with a note, also in «Μαζικές» (as when it is opened)
rep('14 a whole file of last year', 'accounting:oQ(n[0]),missing:[],found:1,sourceNames:[n[0].sourceName]}', 'accounting:oQ(n[0]),missing:[],found:1,one:!0,sourceNames:[n[0].sourceName]}')
rep('14 counted 0', 'previousTo:s,current:l.data,previous:c.found?c.data:null,', 'previousTo:s,current:l.data,previous:c.found?$p0?{...c.data,payroll:0}:c.data:null,')
rep('14 which file', ':uQ(e,t,n,s),r={from:a,to:i,', ':uQ(e,t,n,s),$p0=c.one&&!Number.isFinite(c.data.payroll)?c.sourceNames[0]:"",r={from:a,to:i,')
rep('14 returned', 'baseline:{...l.data}}},comparison:r}}', 'baseline:{...l.data}}},comparison:r,ask:$ask,$pay0:$p0?`Στο ${$p0} δεν βρέθηκε μισθοδοσία· στη σύγκριση λογίστηκε 0.`:""}}')
rep('14 said in the list', ':"χωρίς περσινά στοιχεία"}zp.push(', ':"χωρίς περσινά στοιχεία"}rs.$pay0&&(st+=` · ${rs.$pay0.replace(/\\.$/,"")}`);zp.push(')

# 15) HTML: a dash in «60 Αμοιβή Προσωπ.» is 0, as in the PDF
rep('15 a dash is 0', 'payroll:d.amount??NaN,dataStatus:', 'payroll:d.amount??(d.status==="missing"&&Number.isFinite(r.payroll?.value)?r.payroll.value:NaN),dataStatus:')
rep('15 where it was read', 'source:"HTML · μισθοδοσία"}),{data:o,', 'source:"HTML · μισθοδοσία"}),d.amount===null&&Number.isFinite(o.payroll)&&m.push({field:"payroll",value:o.payroll,source:r.payroll.source.replace("PDF · σελίδα 1 · ","HTML · ")}),{data:o,')

# 17) February against a leap year: the last day of a month against the last day of the month
rep('17 leap year', 'return`${t-1}-${Wi(a)}-${Wi(Math.min(i,ms(t-1,a)))}`}', 'return`${t-1}-${Wi(a)}-${Wi(i===ms(t,a)?ms(t-1,a):Math.min(i,ms(t-1,a)))}`}')

# 16) an ΑΦΜ with spaces; and an error of the check before saving in words, not in code
rep('16 spaces in the ΑΦΜ', '_t=(ft,ye)=>{n($e=>', '_t=(ft,ye)=>{ft==="taxId"&&(ye=ye.replace(/\\s+/g,"")),n($e=>')
rep('16 an error in words', 'function lW(e){let t=Opt.parse(e);', 'function lW(e){let t;try{t=Opt.parse(e)}catch(er){let q=er?.issues?.[0];throw new Error(`Τα στοιχεία δεν αποθηκεύονται: το πεδίο «${hr[q?.path?.at(-1)]||{client:"Επωνυμία",taxId:"ΑΦΜ",units:"Εγκαταστάσεις",from:"Από",to:"Έως"}[q?.path?.at(-1)]||(q?.path||[]).join(".")||"?"}» έχει τιμή που δεν γίνεται δεκτή${q?.code==="too_big"?" (πολύ μεγάλη)":""}.`)}')

# ================================================================ emails
# 13) the email said «κέρδη» and 22% while the report showed a negative taxable result
rep('13 the taxable result as a number', 'return{loss:$tax?ea($tax.loss?-$tax.loss:0):"",', 'return{tv:$tax?Na(l.result-$tax.loss):null,tl:$tax?$tax.loss:0,loss:$tax?ea($tax.loss?-$tax.loss:0):"",')
rep('13 the paragraph about the tax',
    '  v.φόρος = company && C > 0.005 ? "Τα φορολογητέα κέρδη',
    '''  // with «Φορολογητέο αποτέλεσμα» in the report: 22% only when it is a profit, and the losses that were deducted
  let tv = rq.fa && typeof rq.fa.tv == "number" ? rq.fa.tv : null, cut = tv !== null && rq.fa.tl > 0.005
    ? `Το φορολογητέο αποτέλεσμα, μετά τον συμψηφισμό των ζημιών του προηγούμενου έτους (${money(rq.fa.tl)}), είναι ${Math.abs(tv) > 0.005 ? desc(tv) : "μηδενικό"}. ` : "";
  v.φόρος = cut + (company && (tv === null ? C : tv) > 0.005 ? "Τα φορολογητέα κέρδη''')
rep('13 the paragraph about the tax, end', 'με βάση τα οριστικά φορολογητέα κέρδη της χρονιάς." : "";', 'με βάση τα οριστικά φορολογητέα κέρδη της χρονιάς." : "");\n  v.φόρος = v.φόρος.trim();')

# 5) more than 100 emails together: the helper keeps the last 100 sent, the older ones lost «Στάλθηκε» and could be
#    chosen again
rep('5 what left the list of the helper', 'async function $mQPoll() {', '''// emails that the helper does not list any more: it keeps the last 100 sent, and «Καθαρισμός απεσταλμένων» empties them.
// One that left without being seen sent (e.g. canceled in another window) is not chosen again by «Όλοι»
var $mQEnd = new Map();
function $mQSeen(items) {
  let ids = new Set(items.map((x) => x.id)), full = items.filter((x) => x.status === "sent").length >= 100;
  for (let x of $mQS.items)
    ids.has(x.id) || x.status === "failed" || $mQEnd.has(x.id) || $mQEnd.set(x.id, { ...x, status: x.status === "sent" || full ? "sent" : "gone" });
  for (let id of ids) $mQEnd.delete(id);
  return items;
}

async function $mQPoll() {''')
rep('5 at every answer', 'items: Array.isArray(r.items) ? r.items : [], paused: r.paused', 'items: $mQSeen(Array.isArray(r.items) ? r.items : []), paused: r.paused')
rep('5 the rows of the batch', 'qOf = (r) => (r.qid ? qs.items.find((x) => x.id === r.qid) : null)', 'qOf = (r) => (r.qid ? qs.items.find((x) => x.id === r.qid) || $mQEnd.get(r.qid) : null)')
rep('5 not sent again', '["queued", "sending", "waiting", "preparing"].includes(es(r))', '["queued", "sending", "waiting", "preparing", "gone"].includes(es(r))')
rep('5 said on the row', 'waiting: "Περιμένει", preparing: "Ετοιμάζεται…" }', 'waiting: "Περιμένει", preparing: "Ετοιμάζεται…", gone: "Δεν είναι πια στην ουρά" }')

# ================================================================ backup
# 9) the losses typed for a client and the confirmed start go back with a restore; 8) in the shared database the
#    restore (and the first connection of a PC) goes in parts: the helper takes up to 64 MB each time,
#    with a pause between them for the other PCs that wait to save
rep('9 read from the backup', 'let u={id:o.id,...kO(o)};if(i.has(u.id)', 'let u={id:o.id,...kO(o)},$tc=$taxClean(o.tax);$tc&&(u.tax=$tc);if(i.has(u.id)')
rep('8, 9 the restore',
    'return Hu(["clients","records","files"],"readwrite",async i=>{let l=i.objectStore("clients"),n=i.objectStore("records"),s=i.objectStore("files"),c=new Map,r=0,d=0,o=0;for(let u of t.clients){let m=await Ii(l.index("identity").get(u.identity));if(m){c.set(u.id,m.id);continue}',
    'let $g=$sh.cfg?$poSplit(t.records,a):[t.records],$c=new Map,$o={clients:0,records:0,skipped:0};for(let $k=0;$k<$g.length;$k++){let $r;$k&&await new Promise(q=>setTimeout(q,1200));try{$r=await Hu(["clients","records","files"],"readwrite",async i=>{let l=i.objectStore("clients"),n=i.objectStore("records"),s=i.objectStore("files"),c=new Map($c),r=0,d=0,o=0;for(let u of $k?[]:t.clients){let m=await Ii(l.index("identity").get(u.identity));if(m){c.set(u.id,m.id);let $tm=$taxMerge(m.tax,u.tax);$tm&&await Ii(l.put({...m,tax:$tm}));continue}')
rep('8 the records of each part', 'for(let u of t.records){let m=c.get(u.clientId);if(await Ii(', 'for(let u of $g[$k]){let m=c.get(u.clientId);if(await Ii(')
rep('8 all the parts', 'h&&await Ii(s.add({...h,id:Z.id})),d++}return{clients:r,records:d,skipped:o}})}',
    '''h&&await Ii(s.add({...h,id:Z.id})),d++}return{clients:r,records:d,skipped:o,c}})}catch(er){if(!$k)throw er;window.dispatchEvent(new Event("oikonomiko-db-changed"));let e2=new Error(`${er.message} Πριν σταματήσει προστέθηκαν ${$o.records} εγγραφές. Ξαναδοκίμασε με τον ίδιο τρόπο: θα προστεθούν μόνο όσες λείπουν.`);throw e2.code=er.code,e2}$c=$r.c;for(let q of["clients","records","skipped"])$o[q]+=$r[q]}return $o}
// a restore in parts of about 32 MB (a file is up to 30 MB, the helper takes up to 64 MB each time)
function $poSplit(recs,files){let te=new TextEncoder,g=[[]],n=0;for(let u of recs){let b=(files.get(u.id)?.blob.size||0)+te.encode(JSON.stringify(u.snapshot)).length+1500;g.at(-1).length&&n+b>32*1024*1024&&(g.push([]),n=0),g.at(-1).push(u),n+=b}return g}
// what is kept with a client for «Φορολογητέο αποτέλεσμα»: losses typed (over which other amounts), confirmed starts
function $taxClean(t){if(!t||typeof t!="object")return null;let o={loss:{},start:{},over:{}},any=!1,ok=(k,f)=>{for(let[y,v]of Object.entries(t[k]&&typeof t[k]=="object"?t[k]:{}))/^20\\d{2}$/.test(y)&&f(v)&&(o[k][y]=v,any=!0)};return ok("loss",v=>typeof v=="number"&&Number.isFinite(v)&&v>=0&&v<=1e12),ok("start",v=>typeof v=="string"&&ZZ(v)),ok("over",v=>Array.isArray(v)&&v.length<20&&v.every(q=>typeof q=="string"&&/^\\d{1,13}\\.\\d{2}$/.test(q))),any?o:null}
// what is in the database stays; only the years that it does not have are added (null: nothing to add)
function $taxMerge(cur,old){if(!old)return null;let c=cur&&typeof cur=="object"?cur:{},o={...c,loss:{...c.loss},start:{...c.start},over:{...c.over}},ch=!1;for(let y of Object.keys(old.loss))y in o.loss||(o.loss[y]=old.loss[y],old.over[y]&&(o.over[y]=old.over[y]),ch=!0);for(let y of Object.keys(old.start))y in o.start||(o.start[y]=old.start[y],ch=!0);return ch?o:null}''')

# ================================================================ the shared database
# 6) a page refreshed (F5) or closed in the middle of a save left the shared database locked for the whole office for as
#    long as the application stayed open on that PC; so did a SERVER that stopped answering in the middle of a save.
# 7) and what was being saved stayed only in this browser's copy.
# The lock number is written in this browser until it is given back, and what a save changes in the copy is written with
# it («pending») until the SERVER has it. Whoever takes the browser's own lock ($SH_WRITE, released by the browser itself
# when the page goes away) knows that nobody is saving here, so what is left belongs to a page that is gone.
rep('6 taking the lock',
    '''    let t0 = Date.now(), lk;
    for (;;) {
      try {
        lk = await $mApi("/db/lock", {});
        break;
      } catch (er) {
        if (er.code !== "busy") throw er;
        if (Date.now() - t0 > 120000) throw new Error("Η κοινή βάση είναι κλειδωμένη από άλλον υπολογιστή εδώ και 2 λεπτά. Δοκίμασε ξανά σε λίγο.");
        $shSet({ note: "Περιμένω: άλλος υπολογιστής αποθηκεύει στην κοινή βάση…" });
        await new Promise((r) => setTimeout(r, 300 + Math.random() * 700));
      }
    }
    ($sh.lock = lk.lockId), ($sh.lockSize = Number(lk.size));
    try {
      return await fn();
    } finally {
      ($sh.lock = null), ($sh.lockSize = -1);
      $sh.note && $shSet({ note: "" });
      await $mApi("/db/unlock", { lockId: lk.lockId }).catch(() => {});
    }
  };''',
    '''    let t0 = Date.now(), lk, free = null, own = 0;
    try {
      for (;;) {
        let er;
        try {
          free = free || (await $shSolo());
          if (free) {
            await $shClean();
            lk = await $mApi("/db/lock", {});
            break;
          }
          er = new Error("");
        } catch (e) {
          if (e.code !== "busy") throw e;
          er = e;
        }
        let now = Date.now();
        if (now - t0 > 120000) throw new Error("Η κοινή βάση είναι κλειδωμένη από άλλον υπολογιστή εδώ και 2 λεπτά. Δοκίμασε ξανά σε λίγο.");
        // locked by this PC's own helper all this time, and no window here is saving: left behind (e.g. the page was
        // refreshed before it learned the number of its lock). Setting the same folder again releases it
        own = free && /αυτού του υπολογιστή/.test(er.message) ? own || now : 0;
        if (own && now - own > 75000 && $sh.cfg) (own = now), await $mApi("/db/config", { root: $sh.cfg.root }, 60000).catch(() => {});
        $shSet({ note: "Περιμένω: άλλος υπολογιστής αποθηκεύει στην κοινή βάση…" });
        await new Promise((r) => setTimeout(r, 300 + Math.random() * 700));
      }
      ($sh.lock = lk.lockId), ($sh.lockSize = Number(lk.size)), $shHeldSet(lk.lockId, !0);
      return await fn();
    } finally {
      ($sh.lock = null), ($sh.lockSize = -1);
      $sh.note && $shSet({ note: "" });
      // not answered: it stays written, and is given back as soon as the SERVER answers ($shTidy)
      lk && (await $mApi("/db/unlock", { lockId: lk.lockId }).then(() => $shHeldSet(lk.lockId, !1), () => {}));
      free && free();
    }
  };''')
rep('6 left by a page that is gone', '// one writer at a time: across PCs (db.lock on the server) and inside this window\nfunction $shLocked(fn) {', '''var $SH_HELD = "oikonomiko-report-db-held-v1", $SH_WRITE = "oikonomiko-report-db-write";

function $shHeld() {
  try {
    let l = JSON.parse(localStorage.getItem($SH_HELD) || "[]");
    return Array.isArray(l) ? l.filter((x) => typeof x == "string") : [];
  } catch { return []; }
}

function $shHeldSet(id, on) {
  try {
    let l = $shHeld().filter((x) => x !== id);
    on && l.push(id);
    l.length ? localStorage.setItem($SH_HELD, JSON.stringify(l.slice(-20))) : localStorage.removeItem($SH_HELD);
  } catch {}
}

// the lock of this browser: a function that releases it, or null while another window of it is saving
function $shSolo() {
  return new Promise((res) => {
    navigator.locks
      ? navigator.locks.request($SH_WRITE, { ifAvailable: !0 }, (l) => (l ? new Promise((free) => res(free)) : void res(null))).catch(() => res(() => {}))
      : res(() => {});
  });
}

// only with $shSolo: what a page that is gone was saving comes out of this browser's copy (if the SERVER did take it,
// the next reading of the log brings it back), and its lock is given back
async function $shClean() {
  if (!navigator.locks) return;
  let p = await Ii((await $shOpen()).transaction("meta").objectStore("meta").get("pending"));
  p && Array.isArray(p.before) && (await $shRevert(new Map(p.before)));
  for (let id of $shHeld()) await $mApi("/db/unlock", { lockId: id }), $shHeldSet(id, !1);
}

async function $shTidy() {
  if ($sh.lock || !navigator.locks) return;
  if (!$shHeld().length && !(await Ii((await $shOpen()).transaction("meta").objectStore("meta").count("pending")))) return;
  let free = await $shSolo();
  if (!free) return;
  try { await $shClean(); } catch {} finally { free(); }
}

// once in every browser: records that an older version left only in this copy (7). The copy is read again from the
// SERVER, and what was left goes there by the normal way of saving, unless the period exists there meanwhile
async function $shHeal() {
  let st = await $shGetMeta();
  if (!st || st.whole) return;
  let db = await $shOpen(), tx = db.transaction(["clients", "records", "files"]), rs = tx.objectStore("records"), fs = tx.objectStore("files"),
    bad = (await Ii(rs.getAll())).filter((r) => !r.$path), badC = (await Ii(tx.objectStore("clients").getAll())).some((c) => !c.$path);
  if (bad.length || badC) {
    let l = [];
    for (let r of bad) {
      let f = await Ii(db.transaction("files").objectStore("files").get(r.id));
      l.push({ kind: r.kind, snapshot: r.snapshot, f: f && f.blob ? { name: f.name, type: f.type, blob: f.blob } : null });
    }
    let t2 = db.transaction("meta", "readwrite"), d2 = $shDone(t2), ms = t2.objectStore("meta"), was = await Ii(ms.get("orphans"));
    ms.put([...(Array.isArray(was) ? was : []), ...l], "orphans");
    await d2;
    await $shWipe($sh.cfg.dbId);
    $sh.k = (await $shGetMeta()).k;
    await $shPull(!0);
  }
  let t3 = db.transaction("meta", "readwrite"), d3 = $shDone(t3), m3 = t3.objectStore("meta"), s3 = await Ii(m3.get("state"));
  s3 && m3.put({ ...s3, whole: 1 }, "state");
  await d3;
}

async function $shOrphans() {
  let db = await $shOpen(), l = await Ii(db.transaction("meta").objectStore("meta").get("orphans")), left = [];
  if (!Array.isArray(l) || !l.length) return;
  for (let o of l)
    try {
      await HX0(o.snapshot, { kind: o.kind, file: o.f ? new File([o.f.blob], o.f.name, { type: o.f.type }) : void 0 });
    } catch (er) {
      /^Υπάρχει ήδη εγγραφή/.test(er.message) || (left.push(o), console.warn("Οικονομικό Report: εγγραφή που δεν είχε φτάσει στην κοινή βάση", er));
    }
  let tx = db.transaction("meta", "readwrite"), d = $shDone(tx);
  left.length ? tx.objectStore("meta").put(left, "orphans") : tx.objectStore("meta").delete("orphans");
  await d;
  window.dispatchEvent(new Event("oikonomiko-db-changed"));
}

// one writer at a time: across PCs (db.lock on the server), across the windows of this browser and inside this window
function $shLocked(fn) {''')
rep('6 at every reading', 'async function $shPull0() {\n  for (let more', 'async function $shPull0() {\n  await $shTidy();\n  for (let more')
rep('7 at the start', '''  await $shPull(!0);
  // after $sh.ready is set: $shIdentSync waits for it
''', '''  await $shPull(!0);
  await $shHeal();
  // after $sh.ready is set: $shOrphans and $shIdentSync wait for it
  setTimeout(() => $shOrphans().catch((er) => console.warn("Οικονομικό Report: κοινή βάση", er)), 0);
''')
rep('7 written with the change', 'let ops = [], before = new Map(), res = await Hu0(stores, mode, (tx) => fn($shProxy(tx, ops, before)));',
    '''let ops = [], before = new Map(), res = await Hu0([...stores, "meta"], mode, async (tx) => {
        let v = await fn($shProxy(tx, ops, before));
        ops.length && tx.objectStore("meta").put({ before: [...before] }, "pending");
        return v;
      });''')
rep('7 on the SERVER: nothing is pending', '''  let s2 = await Ii(ms.get("state"));
  s2 && s2.offset === st.offset &&''', '''  ms.delete("pending");
  let s2 = await Ii(ms.get("state"));
  s2 && s2.offset === st.offset &&''')
rep('7 nothing to send', '  if (!lineOps.length) return;\n  let line =', '  if (!lineOps.length) return $shRevert(new Map());\n  let line =')
rep('7 taken back', 'tx = db.transaction(["clients", "records", "files"], "readwrite"), d = $shDone(tx);\n  for (let [key, b] of before) {', 'tx = db.transaction(["clients", "records", "files", "meta"], "readwrite"), d = $shDone(tx);\n  tx.objectStore("meta").delete("pending");\n  for (let [key, b] of before) {')
rep('7 read from the start', '  tx.objectStore("meta").put({ dbId, offset: 0,', '  tx.objectStore("meta").delete("pending");\n  tx.objectStore("meta").put({ dbId, offset: 0,')

# ================================================================ small ones found on the way
rep('«Μαζικές»: the ΑΦΜ remembered with «Αποθήκευση στοιχείων»', 'p=await e(f)}catch(er)', 'p=YO(await e(f))}catch(er)')
rep('«Μαζικές»: what to do without ΑΦΜ', 'γράψε το ΑΦΜ (στο «ΑΦΜ, εγκαταστάσεις & μνήμη πελάτη») και πάτησε «Αποθήκευση στη βάση».', 'γράψε το ΑΦΜ (στο «ΑΦΜ, εγκαταστάσεις & μνήμη πελάτη»), πάτησε «Αποθήκευση στοιχείων» και ξανατρέξε τις μαζικές αναφορές.')
rep('the empty database: where the files are', 'children:"Τα αρχεία μένουν σε αυτόν τον browser όταν τα προσθέτεις στη βάση. Κράτα αντίγραφο με το επάνω κουμπί."',
    'children:$sh.cfg?"Τα αρχεία που προσθέτεις στη βάση μένουν στην κοινή βάση του γραφείου.":"Τα αρχεία μένουν σε αυτόν τον browser όταν τα προσθέτεις στη βάση. Κράτα αντίγραφο από το «Κοινή βάση» → «Αντίγραφο βάσης»."')

open(out, 'w', encoding='utf-8').write(html)
print(len(done), 'replacements ->', out)
