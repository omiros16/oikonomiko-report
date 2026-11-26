// The report PDF must not change: every scenario below gives, byte for byte, the PDF of the reference version
// (tests/pdf_hashes.json). Also: every report is one page; this year's file alone with last year's in the database
// gives the same PDF as both files; «Άνοιγμα» from the database gives the same PDF too.
// usage: node tests/pdf_test.js                       check the newest app/ against tests/pdf_hashes.json
//        node tests/pdf_test.js record <app.html>     write tests/pdf_hashes.json from that version (opened as a
//                                                    file if it is V23 or older, else from the stand-in helper)
const path = require('path'); const fs = require('fs'); const os = require('os');
const L = require('./lib');
const [, , mode, refApp] = process.argv;
const record = mode === 'record', APP = record ? path.resolve(refApp) : L.APP;
const OUT = fs.mkdtempSync(path.join(os.tmpdir(), 'pdf-')), HASHES = path.join(__dirname, 'pdf_hashes.json');
const CLOCK = '2026-10-30T10:00:00+02:00';
const LONG = ' ΚΑΙ ΔΙΑΚΡΙΤΙΚΟΣ ΤΙΤΛΟΣ ΔΟΚΙΜΗ ΔΕΛΤΑ ΑΝΑΠΤΥΞΗ ΒΟΡΕΙΟΥ ΕΛΛΑΔΟΣ ΚΑΙ ΝΗΣΩΝ ΑΙΓΑΙΟΥ ΚΑΙ ΙΟΝΙΟΥ ΠΕΛΑΓΟΥΣ ΜΕ ΥΠΟΚΑΤΑΣΤΗΜΑΤΑ';
// pdf-lib keeps the pages in compressed object streams: counted by a PDF reader (pypdf, or pdfinfo of poppler)
const { execFileSync } = require('child_process');
const pages = (f) => {
  try { return +execFileSync('python3', ['-I', '-c', 'import sys, pypdf; print(len(pypdf.PdfReader(sys.argv[1]).pages))', f]).toString().trim(); }
  catch { return +(execFileSync('pdfinfo', [f]).toString().match(/Pages:\s+(\d+)/) || [0, -1])[1]; }
};
(async () => {
  const b = await L.browser();
  const asFile = record && +(path.basename(APP).match(/V(\d+)/) || [0, 0])[1] <= 23;
  const h = asFile ? null : await L.helper(path.join(OUT, 'h'), 47321, { app: APP, env: { MOCK_TOKEN: 'tt' } });
  const open = async () => {
    if (!asFile) return L.openApp(b, h, { clock: CLOCK, token: 'tt' });
    const ctx = await b.newContext({ acceptDownloads: true, viewport: { width: 1360, height: 950 }, locale: 'el-GR', timezoneId: 'Europe/Athens' });
    const p = await ctx.newPage(); await p.clock.setFixedTime(new Date(CLOCK)); p.on('dialog', d => d.accept());
    p.on('pageerror', e => L.errs.push('pageerror: ' + e.message));
    await p.goto('file://' + APP); await p.waitForSelector('main.simple-app'); return p;
  };
  const got = {}, file = (n) => path.join(OUT, n + '.pdf');
  const saved = (p) => L.until(async () => /στη βάση|Υπήρχε ήδη/.test(await p.locator('.save-success').innerText()), 15000);
  const desc = (p) => p.locator('.upload-description').innerText();
  // 1) one company: this year alone, then both years, then «Άνοιγμα» from the database
  let p = await open();
  await L.upload(p, ['900000001_2026.html']); await saved(p); got.alfa_alone = await L.pdf(p, file('alfa_alone'));
  await L.upload(p, ['900000001_2026.html', '900000001_2025.html']); await L.until(async () => /σύγκριση με πέρυσι/.test(await desc(p)));
  await p.waitForTimeout(800); got.alfa_both = await L.pdf(p, file('alfa_both'));
  await p.getByRole('tab', { name: /Βάση δεδομένων/ }).click(); await p.locator('.record-library tbody tr').first().waitFor();
  await p.locator('.record-library tbody tr', { hasText: '2026' }).getByRole('button', { name: 'Άνοιγμα' }).click(); await p.waitForSelector('.report-editor'); await p.waitForTimeout(600);
  got.alfa_open = await L.pdf(p, file('alfa_open'));
  await p.context().close();
  // 2) a quarter: last year first, then this year alone (the comparison comes from the database), then both
  p = await open();
  await L.upload(p, ['900000002_2025_Q1.html']); await saved(p);
  await L.upload(p, ['900000002_2026_Q1.html']); await L.until(async () => /σύγκριση με πέρυσι από το 900000002_2025_Q1/.test(await desc(p)));
  await p.waitForTimeout(800); got.beta_auto = await L.pdf(p, file('beta_auto'));
  await L.upload(p, ['900000002_2026_Q1.html', '900000002_2025_Q1.html']); await L.until(async () => /σύγκριση με πέρυσι/.test(await desc(p)));
  await p.waitForTimeout(800); got.beta_both = await L.pdf(p, file('beta_both'));
  await p.context().close();
  // 3) losses of earlier years: a line more in «Παρατηρήσεις»
  p = await open();
  await L.upload(p, ['900000003_2026.html']); await saved(p); got.gamma = await L.pdf(p, file('gamma'));
  // 4) a name too long for the page: drawn a little smaller, one page
  await L.upload(p, ['900000004_2026.html']); await saved(p);
  const nm = p.getByLabel('Επωνυμία', { exact: true }); await nm.fill((await nm.inputValue()) + LONG); await p.waitForTimeout(300);
  got.delta_long = await L.pdf(p, file('delta_long'));
  await p.context().close();

  const hash = Object.fromEntries(Object.entries(got).map(([k, f]) => [k, L.sha(f)]));
  for (const [k, f] of Object.entries(got)) L.check(`${k}: one page`, pages(f) === 1, `${pages(f)} pages`);
  L.check('this year alone + last year in the database = both files (byte for byte)', hash.beta_auto === hash.beta_both);
  L.check('«Άνοιγμα» from the database = both files (byte for byte)', hash.alfa_open === hash.alfa_both);
  if (record) {
    fs.writeFileSync(HASHES, JSON.stringify({ app: path.basename(APP), clock: CLOCK, sha256: hash }, null, 2) + '\n');
    L.log('written', HASHES);
  } else {
    const ref = JSON.parse(fs.readFileSync(HASHES, 'utf8'));
    for (const k of Object.keys(ref.sha256)) L.check(`${k}: the same PDF as ${ref.app}`, hash[k] === ref.sha256[k], hash[k] === ref.sha256[k] ? '' : `${hash[k]} ≠ ${ref.sha256[k]}`);
  }
  L.log('PDFs in', OUT);
  await L.done(b);
})();
