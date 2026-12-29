
const L = require('./lib');
const fs = require('node:fs'), os = require('node:os'), path = require('node:path');
const {execFileSync} = require('node:child_process');
const root = fs.mkdtempSync(path.join(os.tmpdir(),'report-safety-'));
execFileSync('python3',['-I',path.join(__dirname,'fixes_fixtures.py'),root]);
const file = n=>path.join(root,n);
const input = p=>p.locator('.batch-reports input[type=file]');
async function batch(p,n) {
  await p.getByRole('tab',{name:/Βάση δεδομένων/}).click();
  await input(p).setInputFiles(file(n));
  await p.locator('.batch-zip').waitFor();
}
const actions = '.batch-zip,.batch-mail,.batch-drafts';
(async()=>{
  const b = await L.browser();
  const p = await L.openApp(b);
  await batch(p,'a_2026.html');
  await input(p).setInputFiles(Array.from({length:201},(_,i)=>{
    const dest=file('over-'+i+'.html');
    fs.copyFileSync(file('v_2026.html'),dest);
    return dest;
  }));
  await p.getByText('Εισήγαγε έως 200 αρχεία ανά φορά.',{exact:true}).waitFor({timeout:5000});
  const old=await p.locator(actions).allInnerTexts();
  L.check('A rejected 201-file batch leaves no old actions',old.length===0,old.join(', '));
  await p.context().close();

  // Two windows, one local DB, no connection to real email.
  const h=await L.helper(file('mock'),47321,{env:{MOCK_TOKEN:'tt'}});
  const a=await L.openApp(b,h,{token:'tt'});
  await batch(a,'e_2025_full.html');
  const [download]=await Promise.all([a.waitForEvent('download'),a.locator('.batch-zip').click()]);
  const checkPdf = `import sys, zipfile, email, email.policy, io, pypdf
f=sys.argv[1]
if zipfile.is_zipfile(f):
    with zipfile.ZipFile(f) as z: data=z.read(z.namelist()[0])
else:
    m=email.message_from_bytes(open(f,'rb').read(),policy=email.policy.default)
    data=next(t.get_payload(decode=True) for t in m.walk() if (t.get_filename() or '').endswith('.pdf'))
print(' '.join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(data)).pages))`;
  const pdf=f=>execFileSync('python3',['-I','-c',checkPdf,f],{encoding:'utf8'});
  const before=pdf(await download.path());
  L.check('ZIP has original sales',before.includes('60.000,00'));
  const other=await a.context().newPage();
  await other.goto(a.url());
  await other.locator('input[aria-label="Επιλογή λογιστικού αρχείου"]').setInputFiles(file('e_2025_full_fixed.html'));
  await other.locator('.db-replace').click({timeout:10000});
  await other.locator('.save-success').waitFor();
  await a.locator('.batch-drafts').click();
  const row=a.locator('.mail-rows > li').first();
  const addr=row.locator('input[aria-label^="Email για"]');
  await addr.fill('safety@example.com'); await addr.blur();
  const box=row.locator('button[role=checkbox]');
  if(await box.getAttribute('aria-checked')!=='true')await box.click();
  await a.locator('.mail-draft-all').click();
  const draft=await L.until(async()=>{const dir=path.join(h.work,'drafts');const f=fs.readdirSync(dir).find(n=>n.endsWith('.eml'));return f&&path.join(dir,f)},8000);
  const after=draft?pdf(draft):'';
  const warned=/αναφορά άλλαξε|άλλαξαν τα στοιχεία/i.test(await a.locator('.mail-dialog').innerText());
  L.check('If same-period amounts change, block or preserve reviewed PDF',draft?before===after:warned,
    draft?'draft has revised sales: '+after.includes('62.000,00'):'change warning: '+warned);
  await L.done(b);
})();
