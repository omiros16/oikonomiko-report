const enableTax = async p => {
  const box = p.locator('label.tax-check button[role=checkbox]');
  await box.waitFor();
  if (await box.getAttribute('aria-checked') !== 'true') await box.click();
  await p.waitForTimeout(1200);
};
// «Φορολογητέο αποτέλεσμα» (V26) on two PCs with one shared database (each PC with its helper, the application opened
// as a file): the loss typed on A and the start of a business confirmed on A are found on B, for the same client.
// usage: node tests/tax_shared_test.js
const path = require('path'); const fs = require('fs'); const os = require('os');
const L = require('./lib');
const W = fs.mkdtempSync(path.join(os.tmpdir(), 'taxsh-')), SERVER = path.join(W, 'server');
const ROOT = '\\\\SERVER\\d2\\Οικονομικό Report - κοινή βάση', DBDIR = path.join(SERVER, 'Οικονομικό Report - κοινή βάση');
// a missing element is an empty text (after 2 s: without a limit each one waits 30 s)
const text = (p, sel) => p.locator(sel).innerText({ timeout: 2000 }).catch(() => '');
const connect = async (p, h, first) => {
  await p.locator('.db-open').click();
  if (first) {
    await p.getByLabel('Κωδικός σύνδεσης').waitFor({ timeout: 15000 });
    if (!(await L.until(async () => fs.existsSync(path.join(h.work, 'code.txt')), 5000))) await p.getByRole('button', { name: 'Εμφάνιση κωδικού ξανά' }).click();
    await L.until(async () => fs.existsSync(path.join(h.work, 'code.txt')));
    await p.getByLabel('Κωδικός σύνδεσης').fill(h.code()); await p.getByRole('button', { name: 'Σύνδεση', exact: true }).click();
  }
  await p.locator('.db-root').fill(ROOT); await p.locator('.db-connect').click();
  await p.locator('.mail-dialog .save-success').waitFor({ timeout: 60000 }); await p.getByRole('button', { name: 'Εντάξει' }).click();
  await p.waitForSelector('main.simple-app');
  return !!(await L.until(async () => (await p.locator('.db-open.db-ok').count()) > 0, 60000));
};
async function upload(p, f, rx) {
  const before = await text(p, '.save-success');
  await p.setInputFiles('input[aria-label="Επιλογή λογιστικού αρχείου"]', [path.join(L.FIX, f)]);
  const ok = await L.until(async () => { const t = await text(p, '.save-success'); return t !== before && rx.test(t); }, 30000);
  await p.waitForTimeout(1500);
  if (f.includes("_11m")) await enableTax(p);
  return !!ok;
}
async function make(p) {
  const cb = p.locator('label.confirm button[role=checkbox]');
  await L.until(async () => !(await cb.isDisabled()), 15000);
  (await cb.getAttribute('aria-checked')) !== 'true' && (await cb.click());
  await p.locator('button.generate-button').click(); await p.waitForSelector('#final-report'); await p.waitForTimeout(800);
}
(async () => {
  fs.mkdirSync(SERVER, { recursive: true });
  const hA = await L.helper(path.join(W, 'A'), 47321, { server: SERVER });
  const hB = await L.helper(path.join(W, 'B'), 47322, { server: SERVER, env: { MOCK_TOKEN: 'tb' } });
  const b = await L.browser();
  const A = await L.openApp(b, hA), B = await L.openApp(b, hB, { token: 'tb' });
  L.check('A and B on the shared database', (await connect(A, hA, !0)) && (await connect(B, hB, !1)));
  // A: nothing found for ΖΗΤΑ, 0 typed; and the start of ΗΤΑ confirmed
  await upload(A, '900000006_2026_11m.html', /ΖΗΤΑ/);
  await A.getByLabel('Ζημιές προηγούμενου έτους').fill('0'); await A.waitForTimeout(400); await make(A);
  await upload(A, '900000007_2025_start.html', /ΗΤΑ/); await upload(A, '900000007_2026_11m.html', /ΗΤΑ.*01\/01\/2026–30\/11\/2026/);
  await A.locator('.tax-confirm').click(); await L.until(async () => /2\.000,00\s€/.test(await text(A, '.tax-note')), 15000);
  const log = await L.until(async () => { const t = fs.readFileSync(path.join(DBDIR, 'changes.log'), 'utf8'); return (t.match(/"t":"c"/g) || []).length >= 2 && t; }, 20000);
  L.check('A wrote them to the shared folder (with the client)', !!log);
  // B: the same files, nothing typed: found
  await B.waitForTimeout(9000); // a pull of the shared database (every 8 s)
  await upload(B, '900000006_2026_11m.html', /ΖΗΤΑ/);
  let note = await L.until(async () => { const t = await text(B, '.tax-note'); return /όπως γράφτηκε πριν/.test(t) && t; }, 20000);
  L.check('B: the loss typed on A for ΖΗΤΑ', !!note && /0,00\s€/.test(note) && !(await text(B, '.validation')), note || await text(B, '.validation'));
  await upload(B, '900000007_2026_11m.html', /ΗΤΑ/);
  note = await L.until(async () => { const t = await text(B, '.tax-note'); return /2\.000,00\s€/.test(t) && t; }, 20000);
  L.check('B: the start of ΗΤΑ confirmed on A', !!note && /περσινό 12μηνο/.test(note) && !(await B.locator('.tax-confirm').count()), note || await text(B, '.validation'));
  await L.done(b);
})();
