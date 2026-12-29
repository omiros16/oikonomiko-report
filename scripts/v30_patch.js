// node scripts/v30_patch.js — build V30 once or check the committed copy.
const fs = require('node:fs');
function upgrade(html,edits){for(const [before,after,count=1] of edits){const chunks=html.split(before);if(chunks.length!==count+1)throw Error('Unexpected match count for '+before);html=chunks.join(after)}return html}
const edits = [
  [
    ",$bPending=null,$autoP=",
    ",$autoP="
  ],
  [
    "function m5(){let e=",
    "function m5(){\n  const [$pendingDrop, $setPendingDrop] = (0,Qe.useState)(null);\n  function $batchFiles(files) {\n    $setPendingDrop({files});\n    it(\"database\");\n  }\n  let e="
  ],
  [
    "$bPending=fs,it(\"database\");return",
    "return $batchFiles(fs)",
    2
  ],
  [
    "(hQ,{readFile:u5,",
    "(hQ,{pendingDrop:$pendingDrop,clearDrop:$setPendingDrop,readFile:u5,"
  ],
  [
    "function hQ({readFile:e,",
    "function hQ({pendingDrop,clearDrop,readFile:e,"
  ],
  [
    "(0,Ua.useEffect)(()=>{if($bPending){let q=$bPending;$bPending=null,$bRun(q,\"report\")}},[])",
    "(0,Ua.useEffect)(()=>{\n    if(!pendingDrop){ $consumedDrop.current=null; return; }\n    if( X || $consumedDrop.current === pendingDrop) return;\n    $consumedDrop.current = pendingDrop;\n    clearDrop(null);\n    $bRun(pendingDrop.files,\"report\");\n  },[pendingDrop,X])"
  ],
  [
    "go:(fl,at)=>{_===\"report\"?$multi(fl):(it(\"report\"),setTimeout(()=>at.current.go(fl,at),50))}",
    "go:(fl,batch)=>{\n    if(batch || fl.length>2) return $batchFiles(fl);\n    it(\"report\");\n    $multi(fl);\n  }"
  ],
  [
    "y || (e.dataTransfer.dropEffect = \"none\");",
    "e.dataTransfer.dropEffect = y ? \"copy\" : \"none\";"
  ],
  [
    "let fl = Array.from(e.dataTransfer.files || []);",
    "let fl = Array.from(e.dataTransfer.files || []);\n      if(!fl.length) fl = Array.from(e.dataTransfer.items || []).filter(i=>i.kind===\"file\").map(i=>i.getAsFile()).filter(Boolean);\n      let batch = !!e.target?.closest?.(\".batch-reports\");"
  ],
  [
    "fl.length ? at.current.go(fl, at) :",
    "fl.length ? at.current.go(fl, batch) :"
  ],
  [
    "$useDrop({ok:!h&&!z,",
    "$useDrop({ok:!h&&!z&&!$pendingDrop,"
  ],
  [
    "className:\"simple-app\",children:[(0,ut.jsxs)(tM,",
    "className:\"simple-app\",children:[y?(0,ut.jsx)(\"div\",{role:\"status\",style:{position:\"fixed\",top:\"16px\",left:\"50%\",transform:\"translateX(-50%)\",zIndex:5000,pointerEvents:\"none\",background:\"#123b4b\",borderRadius:10,color:\"white\",padding:\"12px 20px\",boxShadow:\"0 6px 24px #0002\",fontWeight:600},children:\"Άφησε τα αρχεία εδώ για εισαγωγή\"}):null,(0,ut.jsxs)(tM,"
  ],
  [
    "Επίλεξε μαζί τα φετινά και τα περσινά αρχεία όλων των πελατών. Αποθηκεύονται στη βάση, ταιριάζουν ανά ΑΦΜ και βγαίνει μία αναφορά με σύγκριση για κάθε πελάτη, όλες σε ένα αρχείο ZIP.",
    "Σύρε εδώ από 1 έως 200 αρχεία για μαζική δημιουργία. Τα φετινά και τα περσινά αρχεία αντιστοιχίζονται ανά ΑΦΜ. Για κάθε πελάτη δημιουργείται μία αναφορά."
  ],
  [
    "x(!0),W(\"\"),tt([]),$bSet(null);let fr=",
    "x(!0),W(\"\"),tt([]),$bSet(null);\n    requestAnimationFrame(()=>document.querySelector(\".batch-actions\")?.scrollIntoView({block:\"center\"}));\n    let fr="
  ],
  [
    "$bIn=(0,Ua.useRef)(null),",
    "$bIn=(0,Ua.useRef)(null),$consumedDrop=(0,Ua.useRef)(null),"
  ],
  [
    "[$bOut.files,\" αρχεία · \",",
    "[$bOut.files,$bOut.files===1?\" αρχείο · \":\" αρχεία · \","
  ]
];
const result = upgrade(fs.readFileSync('app/Oikonomiko_Report V29.html','utf8'),edits);
const dest = 'app/Oikonomiko_Report V30.html';
if (!fs.existsSync(dest)) fs.writeFileSync(dest,result,{flag:'wx'});
else require('node:assert').ok(fs.readFileSync(dest,'utf8')===result,'V30 differs from the generated build');
