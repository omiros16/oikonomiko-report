// node scripts/v31_patch.js
const fs=require('node:fs');
function upgrade(html,edits){for(const [before,after,count=1] of edits){const chunks=html.split(before);if(chunks.length!==count+1)throw Error('Unexpected match count for '+before);html=chunks.join(after)}return html}
const edits=[
  [
    "Καθαρισμός περσινών\"}):null]})]})]}),Number.isFinite(l.adjustments)",
    "Καθαρισμός περσινών\"}):null]})]})]},`${$txSeq}:${$txOn}`),Number.isFinite(l.adjustments)"
  ],
  [
    "async function $bRun(fl,src){let fs=",
    "async function $bRun(fl,src){$bSet(null);tt([]);let fs="
  ],
  [
    "x(!0),W(\"\"),tt([]),$bSet(null);\n    requestAnimationFrame",
    "x(!0),W(\"\");\n    requestAnimationFrame"
  ],
  [
    "mail:{cid,pf:pd.from,pt:pd.to,dates:rq.dates,period:rq.period,tax:$to}",
    "mail:{cid,pf:pd.from,pt:pd.to,dates:rq.dates,period:rq.period,tax:$to,reviewed:JSON.stringify(rq)}"
  ],
  [
    "function $mClientReport(cid, from, to, tax) {",
    "function $mClientReport(cid, from, to, tax, reviewed) {"
  ],
  [
    "  return { rq, vars: $mFacts(dd, rs.parsed.details, cmp, rq) };",
    "  // Match the complete report used for the ZIP, including identity and comparison.\n  if (reviewed !== JSON.stringify(rq)) throw new Error(\"Η αναφορά άλλαξε στη βάση. Ξανατρέξε τις μαζικές αναφορές.\");\n  return { rq, vars: $mFacts(dd, rs.parsed.details, cmp, rq) };"
  ],
  [
    "$mClientReport(r.cid, r.pf, r.pt, r.tax);",
    "$mClientReport(r.cid, r.pf, r.pt, r.tax, r.reviewed);",
    2
  ],
  [
    "    if (r.vars) return upd(i, { view: !0 });",
    "    // Revalidate the report each time the preview opens."
  ]
];
const output=upgrade(fs.readFileSync('app/Oikonomiko_Report V30.html','utf8'),edits);
const dest='app/Oikonomiko_Report V31.html';
if (!fs.existsSync(dest)) fs.writeFileSync(dest,output,{flag:'wx'});
else require('node:assert').ok(fs.readFileSync(dest,'utf8')===output,'V31 differs from generated file');
