// Run from the repository root with node scripts/v29_patch.js
const fs = require('node:fs');
function upgrade(s){
 function edit(a,b){
  if(s.split(a).length!==2)throw Error('Δεν βρέθηκε μοναδικά το '+a)
  s=s.replace(a,()=>b)
 }
 edit('$txUser??$txAuto(l.from,l.to)','$txUser??false')
 edit('$txKp=`','$txKp=`${$txSeq}|')
 edit('μόνο του στο 11μηνο','μόνο αν το επιλέξεις')
 edit('[$btx,$btxS]=(0,Ua.useState)("auto")','[$btx,$btxS]=(0,Ua.useState)("no")')
 let btn=s.match(/\(0,Wt\.jsx\)\(aa,\{variant:"outline",className:"batch-mail".*?children:"Αποστολή email"\}\)/)[0]
 let draft=btn.replace('batch-mail','batch-drafts').replace('Αποστολή email','Πρόχειρα Gmail').replace('$mbS({','$mbS({draft:true,')
 edit(btn,'(0,Wt.jsxs)(Wt.Fragment,{children:['+draft+','+btn+']})')
 edit('$MailBatch,{items:','$MailBatch,{draft:$mb.draft,items:')
 edit('function $MailBatch({ items','function $MailBatch({ draft, items')
 edit('title: "Αποστολή αναφορών με email"','title: draft?"Πρόχειρα Gmail · Έλεγχος παραληπτών":"Αποστολή αναφορών με email"')
 edit('st.queue ? $mj.jsx(aa, { variant: "outline", className: "mail-draft-all"','draft && st.queue ? $mj.jsx(aa, { variant: "outline", className: "mail-draft-all"')
 edit('$mj.jsx(aa, { className: "mail-send", disabled: busy || !chosen.length','draft ? (st.queue?null:"Απαιτείται Βοηθός 8") : $mj.jsx(aa, { className: "mail-send", disabled: busy || !chosen.length')
 edit('$bSet({src,hold,reports:', 'requestAnimationFrame(()=>document.querySelector(".batch-actions")?.scrollIntoView({block:"center"})),$bSet({src,hold,reports:')
 return s
}
const result = upgrade(fs.readFileSync('app/Oikonomiko_Report V28.html','utf8'));
const dest = 'app/Oikonomiko_Report V29.html';
if (!fs.existsSync(dest)) fs.writeFileSync(dest,result,{flag:'wx'});
else require('node:assert').ok(fs.readFileSync(dest,'utf8')===result,'V29 differs from the generated build');
