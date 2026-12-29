const enableTax = async p => {
  const box = p.locator('label.tax-check button[role=checkbox]');
  await box.waitFor();
  if (await box.getAttribute('aria-checked') !== 'true') await box.click();
  await p.waitForTimeout(1200);
};
// «Φορολογητέο αποτέλεσμα» (V26), with made-up clients (tests/fixtures/9000000{05..08}_*):
//  - last year's whole year in the database gives the loss (its taxable result, when negative); the PDF shows the card
//    and the row «Ζημιές προηγούμενου έτους», on one page; without the checkbox the PDF is the one of V25
//  - the database and this year's file disagree: no report until the right amount is typed; it is kept for the client
//  - nothing anywhere: typed by hand (0), kept, found again with «Άνοιγμα»
//  - last year's record starts on 05/06 (start of the business): used only after the one confirmation
//  - only this year's file has the loss; a period not from 01/01 has no checkbox
//  - V25 opens the same database without errors (clients with the new field)
//  - «Μαζικές αναφορές»: the 11-month report with the taxable result, the client without a certain loss listed; the
//    email of «Μαζικές αναφορές» carries the same PDF
// usage: node tests/tax_test.js
const path = require('path'); const fs = require('fs'); const os = require('os'); const { execFileSync } = require('child_process');
const L = require('./lib');
const W = fs.mkdtempSync(path.join(os.tmpdir(), 'tax-')), CLOCK = '2026-12-03T10:00:00+02:00';
const V25 = path.join(L.REPO, 'app', 'Oikonomiko_Report V25.html');
const pdfText = (f) => { const o = execFileSync('python3', ['-I', '-c', 'import sys, pypdf; r = pypdf.PdfReader(sys.argv[1]); print(len(r.pages)); print("\\n".join(p.extract_text() for p in r.pages))', f]).toString(); return { pages: +o.split('\n')[0], text: o }; };
const emlPdfText = (f) => execFileSync('python3', ['-I', '-c', `import sys, io, email, email.policy, pypdf
m = email.message_from_bytes(open(sys.argv[1], 'rb').read(), policy=email.policy.default)
for p in m.walk():
    if p.get_content_type() == 'application/pdf':
        print(pypdf.PdfReader(io.BytesIO(p.get_content())).pages[0].extract_text())`, f]).toString();
// a missing element is an empty text (after 2 s: without a limit each one waits 30 s)
const text = (p, sel) => p.locator(sel).innerText({ timeout: 2000 }).catch(() => '');
const taxBox = (p) => p.locator('label.tax-check button[role=checkbox]');
async function upload(p, f, rx) {
  const before = await text(p, '.save-success');
  await p.setInputFiles('input[aria-label="Επιλογή λογιστικού αρχείου"]', [path.join(L.FIX, f)]);
  // the same period again with other amounts: the database asks; keep the old one
  const ok = await L.until(async () => {
    if (await p.locator('.db-keep').isVisible().catch(() => !1)) await p.locator('.db-keep').click();
    const t = await text(p, '.save-success');
    return t !== before && rx.test(t);
  }, 20000);
  // a question of the database that comes a little later
  for (let k = 0; k < 8; k++) { await p.waitForTimeout(250); if (await p.locator('.db-keep').isVisible().catch(() => !1)) await p.locator('.db-keep').click(); }
  await p.waitForTimeout(1200);
  return !!ok;
}
async function report(p, name) {
  const cb = p.locator('label.confirm button[role=checkbox]');
  await L.until(async () => !(await cb.isDisabled()), 15000);
  (await cb.getAttribute('aria-checked')) !== 'true' && (await cb.click());
  await p.locator('button.generate-button').click(); await p.waitForSelector('#final-report'); await p.waitForTimeout(500);
  const [d] = await Promise.all([p.waitForEvent('download'), p.getByRole('button', { name: 'Λήψη PDF' }).click()]);
  const f = path.join(W, name + '.pdf'); await d.saveAs(f); return f;
}
const storedLoss = (p, taxId) => p.evaluate((t) => new Promise((res) => {
  const rq = indexedDB.open('oikonomiko-report-local-v1');
  rq.onsuccess = () => { const g = rq.result.transaction('clients').objectStore('clients').getAll(); g.onsuccess = () => res(g.result.find((c) => c.taxId === t)?.tax || null); };
  rq.onerror = () => res(null);
}), taxId);

(async () => {
  const b = await L.browser();
  const p = await L.openApp(b, null, { clock: CLOCK });
  // 1) last year's whole year (loss 5.000,00), then this year's 11 months: the loss comes from the database
  L.check('a whole year from 01/01: the checkbox is there, not checked', await upload(p, '900000005_2025_full.html', /01\/01\/2025–31\/12\/2025/)
    && (await taxBox(p).count()) === 1 && (await taxBox(p).getAttribute('aria-checked')) === 'false');
  await upload(p, '900000005_2026_11m.html', /ΕΨΙΛΟΝ.*01\/01\/2026–30\/11\/2026/);
  L.check('11 months: off by default', (await taxBox(p).getAttribute('aria-checked')) === 'false');
  await enableTax(p);
  let note = await text(p, '.tax-note');
  L.check('the loss from last year\'s whole year in the database', /5\.000,00\s€/.test(note) && /περσινό 12μηνο/.test(note) && /Φορολογητέο αποτέλεσμα: 19\.000,00\s€/.test(note), note);
  let pdf = pdfText(await report(p, 'e_tax'));
  L.check('PDF: «ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ» 19.000,00 € and «Ζημιές προηγούμενου έτους» -5.000,00 €, one page', pdf.pages === 1 && /ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ\s*19\.000,00 €/.test(pdf.text)
    && /Καθαρά κέρδη μετά τον συμψηφισμό ζημιών προηγούμενου έτους/.test(pdf.text) && /Ζημιές προηγούμενου έτους\s*-5\.000,00 €/.test(pdf.text) && !/ΜΙΚΤΟ ΚΕΡΔΟΣ ΕΠΙ ΚΟΣΤΟΥΣ/.test(pdf.text));
  // the same report without the checkbox: the PDF of V25, byte for byte
  await taxBox(p).click(); await p.waitForTimeout(300);
  const off = await report(p, 'e_off');
  L.check('without the checkbox: no taxable result in the PDF', !/ΦΟΡΟΛΟΓΗΤΕΟ|Ζημιές προηγούμενου/.test(pdfText(off).text));
  const p25 = await L.openApp(b, null, { clock: CLOCK, app: V25 });
  await upload(p25, '900000005_2025_full.html', /01\/01\/2025–31\/12\/2025/); await upload(p25, '900000005_2026_11m.html', /ΕΨΙΛΟΝ.*01\/01\/2026–30\/11\/2026/);
  const old = await report(p25, 'e_v25'); await p25.context().close();
  L.check('… and the same PDF as V25, byte for byte', L.sha(off) === L.sha(old));
  await taxBox(p).click(); await p.waitForTimeout(300);

  // 2) this year's file says 4.000,00, the database 5.000,00: no report until the right one is typed; kept for the client
  await upload(p, '900000005_2026_11m_4000.html', /Κρατήθηκε η εγγραφή της βάσης/);
  await enableTax(p);
  let needs = await text(p, '.validation');
  L.check('different losses: the report waits', /διαφορετικές ζημιές προηγούμενου έτους/.test(needs) && /5\.000,00/.test(needs) && /4\.000,00/.test(needs)
    && await p.locator('label.confirm button[role=checkbox]').isDisabled(), needs);
  await p.getByLabel('Ζημιές προηγούμενου έτους').fill('5000'); await p.waitForTimeout(400);
  note = await text(p, '.tax-note');
  needs = await text(p, '.validation');
  L.check('typed in «Περσινά στοιχεία»: used', !needs && /5\.000,00\s€/.test(note) && /Περσινά στοιχεία/.test(note), needs || note);
  pdf = pdfText(await report(p, 'e_typed'));
  L.check('PDF with the typed loss', /ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ\s*19\.000,00 €/.test(pdf.text));
  L.check('kept for the client and the year', (await storedLoss(p, '900000005'))?.loss?.['2026'] === 5000, JSON.stringify(await storedLoss(p, '900000005')));

  // 3) nothing anywhere: typed by hand (0), kept, found again with «Άνοιγμα»
  await upload(p, '900000006_2026_11m.html', /ΖΗΤΑ/);
  await enableTax(p);
  needs = await text(p, '.validation');
  L.check('nothing found: the report waits for the amount', /δεν βρέθηκαν με σιγουριά/.test(needs) && await p.getByLabel('Ζημιές προηγούμενου έτους').isVisible(), needs);
  await p.getByLabel('Ζημιές προηγούμενου έτους').fill('0'); await p.waitForTimeout(400);
  pdf = pdfText(await report(p, 'z_zero'));
  L.check('0: the taxable result is the profit, the row says 0,00 €', /ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ\s*20\.000,00 €/.test(pdf.text) && /Ζημιές προηγούμενου έτους\s*0,00 €/.test(pdf.text));
  await L.until(async () => (await storedLoss(p, '900000006'))?.loss?.['2026'] === 0, 10000);
  await p.getByRole('tab', { name: /Βάση δεδομένων/ }).click(); await p.locator('.record-library tbody tr').first().waitFor();
  await p.locator('.record-library tbody tr', { hasText: '2026' }).getByRole('button', { name: 'Άνοιγμα' }).click(); await p.waitForSelector('.report-editor'); await p.waitForTimeout(1200);
  await enableTax(p);
  note = await text(p, '.tax-note');
  L.check('«Άνοιγμα»: the amount typed before is found', /0,00\s€/.test(note) && /όπως γράφτηκε πριν/.test(note) && !(await text(p, '.validation')), note);

  // 4) a business that started on 05/06/2025: last year's record is used after the one confirmation
  await upload(p, '900000007_2025_start.html', /ΗΤΑ.*05\/06\/2025–31\/12\/2025/);
  L.check('a period not from 01/01: no checkbox', (await taxBox(p).count()) === 0);
  await upload(p, '900000007_2026_11m.html', /ΗΤΑ.*01\/01\/2026–30\/11\/2026/);
  await enableTax(p);
  needs = await text(p, '.validation');
  L.check('last year\'s record from 05/06: asked once', /χρειάζεται επιβεβαίωση/.test(needs) && await p.locator('.tax-confirm').isVisible(), needs);
  await p.locator('.tax-confirm').click(); await L.until(async () => /2\.000,00\s€/.test(await text(p, '.tax-note')), 10000);
  pdf = pdfText(await report(p, 'h_start'));
  L.check('… confirmed: its loss is used and kept', /ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ\s*13\.000,00 €/.test(pdf.text) && (await storedLoss(p, '900000007'))?.start?.['2025'] === '2025-06-05');

  // 5) only this year's file has the loss
  await upload(p, '900000008_2026_11m.html', /ΘΗΤΑ/);
  await enableTax(p);
  note = await text(p, '.tax-note');
  L.check('the loss of this year\'s file', /1\.500,00\s€/.test(note) && /φετινό λογιστικό αποτέλεσμα/.test(note) && /8\.500,00\s€/.test(note), note);

  // 6) the previous version opens the same database: clients with the new field, no error
  const p25b = await p.context().newPage(), e25 = [];
  p25b.on('pageerror', (e) => e25.push(e.message));
  await p25b.goto('file://' + V25); await p25b.waitForSelector('main.simple-app');
  await p25b.getByRole('tab', { name: /Βάση δεδομένων/ }).click(); await p25b.waitForTimeout(1500);
  const opts = await p25b.locator('.client-picker select option').allInnerTexts();
  L.check('V25 opens the same database without errors', !e25.length && opts.some((t) => /900000005/.test(t)), e25.join(' | ') || `${opts.length} options`);
  await p.context().close();

  // 7) «Μαζικές αναφορές» (another PC: empty database) and their email
  const h = await L.helper(path.join(W, 'h'), 47321, { env: { MOCK_TOKEN: 'tt' } }), dialogs = [];
  const q = await L.openApp(b, h, { token: 'tt', clock: CLOCK, dialogs });
  await q.getByRole('tab', { name: /Βάση δεδομένων/ }).click();
  L.check('Batch: tax off by default', (await q.locator('.batch-tax select').inputValue()) === 'no');
  await q.locator('.batch-tax select').selectOption('auto');
  await q.locator('.batch-reports input[type=file]').setInputFiles(['900000005_2025_full.html', '900000005_2026_11m.html', '900000006_2026_11m.html'].map((f) => path.join(L.FIX, f)));
  await q.locator('.batch-reports h3').first().waitFor({ timeout: 120000 }); await q.waitForTimeout(800);
  const all = await text(q, '.batch-reports');
  L.check('ΕΨΙΛΟΝ: with the taxable result', /ΕΨΙΛΟΝ[\s\S]*φορολογητέο αποτέλεσμα \(ζημιές προηγούμενου έτους 5\.000,00\s€\)/.test(all), all.slice(0, 400));
  L.check('ΖΗΤΑ: listed without a report, what to do', /ΖΗΤΑ[\s\S]*δεν βρέθηκαν με σιγουριά[\s\S]*Άνοιξε την περίοδο/.test(all));
  await q.locator('.batch-mail').click(); await q.locator('.mail-rows > li').first().waitFor();
  const li = q.locator('.mail-rows > li').first(), inp = li.locator('input[aria-label^="Email για"]');
  await inp.fill('epsilon@example.com'); await inp.blur();
  const cb = li.locator('button[role=checkbox]'); (await cb.getAttribute('aria-checked')) !== 'true' && (await cb.click());
  await q.waitForTimeout(600); await q.locator('.mail-send').click();
  const eml = await L.until(async () => { const d = path.join(h.work, 'outbox'); const l = fs.existsSync(d) ? fs.readdirSync(d) : []; return l.length && path.join(d, l[0]); }, 60000);
  const mt = eml ? emlPdfText(eml) : '';
  L.check('the email of «Μαζικές αναφορές»: its PDF has the taxable result', /ΦΟΡΟΛΟΓΗΤΕΟ ΑΠΟΤΕΛΕΣΜΑ\s*19\.000,00 €/.test(mt) && /Ζημιές προηγούμενου έτους\s*-5\.000,00 €/.test(mt), mt.slice(0, 200));
  await L.done(b);
})();
