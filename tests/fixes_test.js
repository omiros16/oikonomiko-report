const enableTax = async p => {
  const box = p.locator('label.tax-check button[role=checkbox]');
  await box.waitFor();
  if (await box.getAttribute('aria-checked') !== 'true') await box.click();
  await p.waitForTimeout(1200);
};
// The bugs of V26 that V27 fixes and the bugs of V27 that V28 fixes (v28_…), one case for each, with made-up clients
// (tests/fixes_fixtures.py). Every case fails on the version before: APP="$PWD/app/Oikonomiko_Report V26.html" node tests/fixes_test.js
// The cases do not depend on each other (own browser context, own stand-in helpers): 4 run at the same time.
// usage: node tests/fixes_test.js [case ...]        (no case: all)
const path = require('path'); const fs = require('fs'); const os = require('os'); const { execFileSync } = require('child_process');
const L = require('./lib');
const W = fs.mkdtempSync(path.join(os.tmpdir(), 'fix-')), FX = path.join(W, 'fx'), CLOCK = '2026-12-03T10:00:00+02:00';
execFileSync('python3', ['-I', path.join(__dirname, 'fixes_fixtures.py'), FX]);
const ROOT = '\\\\SERVER\\d2\\Οικονομικό Report - κοινή βάση';
const text = (p, sel) => p.locator(sel).first().innerText({ timeout: 500 }).catch(() => '');
const file = (f) => path.join(FX, f);
const visible = (p, sel) => p.locator(sel).first().isVisible().catch(() => false);
// upload in «Αναφορά» until the database answers; a question about a period that exists: replace it
async function up(p, files, rx, ms = 20000) {
  const before = await text(p, '.save-success');
  await p.setInputFiles('input[aria-label="Επιλογή λογιστικού αρχείου"]', [].concat(files).map(file));
  const ok = await L.until(async () => { if (await visible(p, '.db-replace')) await p.locator('.db-replace').click(); const t = await text(p, '.save-success'); return t !== before && rx.test(t); }, ms);
  await p.waitForTimeout(900);
  if (/e_2026_11m|z_2026_11m.*z_2025_full/.test(String(files))) await enableTax(p);
  return !!ok;
}
const uploadOnly = async (p, f) => { await p.setInputFiles('input[aria-label="Επιλογή λογιστικού αρχείου"]', file(f)); await p.waitForSelector('.report-editor'); };
const tab = async (p, rx) => { await p.getByRole('tab', { name: rx }).click(); await p.waitForTimeout(700); };
const open = async (p, row) => { await p.locator('.record-library tbody tr', { hasText: row }).first().getByRole('button', { name: 'Άνοιγμα' }).click(); await p.waitForSelector('.report-editor'); await p.waitForTimeout(1200); };
async function batch(p, files, ms = 60000) {
  await tab(p, /Βάση δεδομένων/);
  await p.locator('.batch-tax select').selectOption('auto');
  await p.locator('.batch-reports input[type=file]').setInputFiles([].concat(files).map(file));
  await p.waitForTimeout(400);
  await L.until(async () => { if (await visible(p, '.db-replace')) await p.locator('.db-replace').click(); return (await p.locator('.batch-reports h3').count()) > 0; }, ms);
  await p.waitForTimeout(500); return text(p, '.batch-reports');
}
async function gen(p) {
  const cb = p.locator('label.confirm button[role=checkbox]');
  await L.until(async () => !(await cb.isDisabled()), 8000);
  (await cb.getAttribute('aria-checked')) !== 'true' && (await cb.click({ timeout: 3000 }));
  (await visible(p, '#final-report')) || (await p.locator('button.generate-button').click({ timeout: 3000 }));
  await p.waitForSelector('#final-report'); await p.waitForTimeout(500); return text(p, '#final-report');
}
const store = (p, s, db = 'oikonomiko-report-local-v1') => p.evaluate(([s, d]) => new Promise((r) => { const q = indexedDB.open(d); q.onsuccess = () => { const g = q.result.transaction(s).objectStore(s).getAll(); g.onsuccess = () => { r(JSON.parse(JSON.stringify(g.result))); q.result.close(); }; }; }), [s, db]);
async function connect(p) {
  await p.locator('.db-open').click(); await p.locator('.db-root').fill(ROOT); await p.locator('.db-connect').click();
  await p.locator('.mail-dialog .save-success').waitFor({ timeout: 40000 });
  await p.getByRole('button', { name: 'Εντάξει' }).click(); await p.waitForSelector('main.simple-app');
  return !!(await L.until(async () => (await p.locator('.db-open.db-ok').count()) > 0, 30000));
}
const logLines = (srv) => { const f = path.join(srv, 'Οικονομικό Report - κοινή βάση', 'changes.log'); return fs.existsSync(f) ? fs.readFileSync(f, 'utf8').split('\n').filter(Boolean) : []; };
const PC = { env: { MOCK_TOKEN: 't' } };
// two PCs (or one) on the same SERVER folder
async function office(b, name, port, n = 1) {
  const srv = path.join(W, name, 'server'); fs.mkdirSync(srv, { recursive: true });
  const out = { srv, h: [], p: [] };
  for (let i = 0; i < n; i++) {
    out.h.push(await L.helper(path.join(W, name, 'pc' + i), port + i, { ...PC, server: srv }));
    const p = await L.openApp(b, out.h[i], { token: 't' }); out.p.push(p);
    L.check(`${name}: PC ${i + 1} is connected`, await connect(p));
  }
  return out;
}
const clientsOf = (p) => p.locator('.client-picker select option').allInnerTexts();

const CASES = {
  // the loss (and the comparison) of a record that was replaced meanwhile
  async loss_refreshed(b) {
    const p = await L.openApp(b, null, { clock: CLOCK });
    await up(p, 'e_2025_full.html', /2025/); await up(p, 'e_2025_11m.html', /2025/); await up(p, 'e_2026_11m.html', /2026/);
    await tab(p, /Βάση/); await open(p, '30/11/2026'); await enableTax(p);
    L.check('1 the loss first', /5\.000,00/.test(await text(p, '.tax-note')), await text(p, '.tax-note'));
    await batch(p, ['e_2025_full_fixed.html']);
    await tab(p, /Βάση/); await open(p, '30/11/2026'); await enableTax(p);
    L.check('1 last year replaced, «Άνοιγμα» again: the new loss', /3\.000,00.*21\.000,00/.test(await text(p, '.tax-note')), await text(p, '.tax-note'));
    await batch(p, ['e_2025_full.html', 'e_2025_11m_fixed.html']); await tab(p, /Αναφορά/); await p.waitForTimeout(500);
    L.check('1 replaced again, back to «Αναφορά» without «Άνοιγμα»: the new loss', /5\.000,00.*19\.000,00/.test(await text(p, '.tax-note')), await text(p, '.tax-note'));
    const g = await gen(p);
    L.check('1 … and the new amounts in the comparison', /56\.000,00/.test(g) && !/55\.000,00/.test(g));
  },
  // a slow save of the file uploaded before
  async slow_save(b) {
    const { p: [p], h: [h] } = await office(b, 'slow', 47401);
    await batch(p, ['e_2025_full.html', 'z_2025_full.html', 'z_2026_11m.html']); await tab(p, /Αναφορά/);
    await p.context().route('http://127.0.0.1:47321/db/lock', async (r) => { await new Promise((z) => setTimeout(z, 7000)); await r.continue({ url: r.request().url().replace('47321', String(h.port)) }).catch(() => {}); });
    await uploadOnly(p, 'e_2026_11m.html');
    await tab(p, /Βάση/); await p.locator('.client-picker select').selectOption({ label: 'ΔΟΚΙΜΗ ΖΗΤΑ ΑΕ · 900000006' }); await p.waitForTimeout(700); await open(p, '30/11/2026'); await enableTax(p);
    await L.until(async () => (await store(p, 'records', 'oikonomiko-report-shared-cache-v1')).filter((r) => r.$path).length === 4, 20000); await p.waitForTimeout(1500);
    const n = await text(p, '.tax-note');
    L.check('2 the save of another client ended: this report keeps its own loss (0)', /έτους: 0,00.*20\.000,00/.test(n), n);
    await p.context().unroute('http://127.0.0.1:47321/db/lock');
    await tab(p, /Βάση/); L.check('2 the client saved late is in the list', (await clientsOf(p)).some((x) => /ΕΨΙΛΟΝ/.test(x)));
    // a save that fails after another report was opened is still said
    let on = true; await p.context().route('http://127.0.0.1:47321/db/lock', async (r) => { if (!on) return r.fallback(); await new Promise((z) => setTimeout(z, 3000)); on = false; await r.fulfill({ status: 500, headers: { 'Access-Control-Allow-Origin': '*' }, contentType: 'application/json', body: '{"ok":false,"code":"error","error":"δοκιμή: ο δίσκος γέμισε"}' }); });
    await tab(p, /Αναφορά/); await uploadOnly(p, 'a_2026.html'); await tab(p, /Βάση/); await open(p, '30/11/2026'); await enableTax(p); await p.waitForTimeout(4000);
    L.check('2 … a save that failed meanwhile is said', /a_2026\.html: .*ο δίσκος γέμισε/.test(await text(p, '.final-panel .inline-error')), await text(p, '.final-panel .inline-error'));
  },
  // last year's record corrected by hand
  async corrected_by_hand(b) {
    const p = await L.openApp(b, null, { clock: CLOCK });
    await up(p, 'e_2025_full.html', /2025/); await p.getByLabel('Καθαρά έσοδα').fill('57000'); await p.waitForTimeout(300);
    await p.getByRole('button', { name: 'Ενημέρωση στη βάση' }).click(); await p.waitForTimeout(1200);
    await up(p, 'e_2026_11m.html', /2026/);
    const n = await text(p, '.tax-note');
    L.check('3 the loss of the corrected record (8.000), and that it was corrected', /8\.000,00.*διορθώσεις.*16\.000,00/.test(n), n);
  },
  // only the last quarter of last year in the database
  async quarter_or_start(b) {
    const p = await L.openApp(b, null, { clock: '2027-01-20T10:00:00+02:00' });
    await up(p, 'k_2025_Q4.html', /2025/); await up(p, 'k_2026_full.html', /2026/); const cb = p.locator('label.tax-check button'); (await cb.getAttribute('aria-checked')) === 'true' && (await cb.click());
    let g = await gen(p);
    L.check('4 a quarter of last year: no claim about the start, no comparison', !/ξεκίνησε/.test(g) && !/20\.000,00/.test(g) && /Δεν υπάρχουν στοιχεία/.test(g));
    L.check('4 … and the question', /01\/10\/2025–31\/12\/2025.*ξεκίνησε στις 01\/10\/2025/.test((await text(p, '.start-ask')).replace(/\n/g, ' ')), await text(p, '.start-ask'));
    let t = await batch(p, ['k_2026_full.html']);
    L.check('4 «Μαζικές»: no comparison, and what to do', /χωρίς σύγκριση· πέρυσι υπάρχει μόνο 01\/10\/2025–31\/12\/2025/.test(t), (t.match(/2026 ·[^\n]*|ΕΤΟΣ[^\n]*/) || [''])[0]);
    // the answer, from the report opened from «Μαζικές»
    await p.locator('.batch-reports li', { hasText: 'ΚΑΠΠΑ' }).getByRole('button', { name: 'Άνοιγμα' }).click(); await p.waitForTimeout(1000);
    await p.locator('.start-ask button').click(); await p.waitForTimeout(800);
    g = await gen(p); L.check('4 confirmed: the comparison and the note', /ξεκίνησε στις 01\/10\/2025/.test(g) && /20\.000,00/.test(g) && !(await visible(p, '.start-ask')));
    L.check('4 … kept for the client', JSON.stringify((await store(p, 'clients'))[0].tax?.start) === '{"2025":"2025-10-01"}');
    t = await batch(p, ['k_2026_full.html']); L.check('4 … «Μαζικές» compares now', /με σύγκριση με πέρυσι/.test(t));
    await tab(p, /Βάση/); await open(p, '31/12/2026'); g = await gen(p); L.check('4 … and «Άνοιγμα» does not ask again', /20\.000,00/.test(g) && !(await visible(p, '.start-ask')));
    // both files together, a new client; and a start in the middle of a month, as before without a question
    await up(p, ['s_2026_full.html', 's_2025_start.html'], /ΣΙΓΜΑ/); g = await gen(p).catch(() => '');
    L.check('4 a start on 05/06: compared without a question', /ξεκίνησε στις 05\/06\/2025/.test(g) && /21\.000,00/.test(g) && !(await visible(p, '.start-ask')));
  },
  async quarter_two_files(b) {
    const p = await L.openApp(b, null, { clock: '2027-01-20T10:00:00+02:00' });
    await up(p, ['k_2026_full.html', 'k_2025_Q4.html'], /ΚΑΠΠΑ/); const cb = p.locator('label.tax-check button'); (await cb.getAttribute('aria-checked')) === 'true' && (await cb.click());
    let g = await gen(p); L.check('4 two files, last year only a quarter: no comparison, asked', !/ξεκίνησε/.test(g) && !/20\.000,00/.test(g) && (await visible(p, '.start-ask')));
    await p.locator('.start-ask button').click(); await p.waitForTimeout(1000); g = await gen(p);
    L.check('4 … confirmed: compared, and kept', /ξεκίνησε στις 01\/10\/2025/.test(g) && /20\.000,00/.test(g) && (await store(p, 'clients'))[0].tax?.start?.[2025] === '2025-10-01');
  },
  // 110 emails: the helper keeps the last 100 sent
  async many_emails(b) {
    const work = path.join(W, 'mails'); fs.mkdirSync(work); const recipients = {};
    for (let i = 1; i <= 110; i++) recipients['8' + String(i).padStart(8, '0')] = { to: `p${i}@example.com`, cc: '', templateId: '' };
    fs.writeFileSync(path.join(work, 'settings.json'), JSON.stringify({ recipients, token: 't' }));
    const h = await L.helper(work, 47411, { keep: true }), p = await L.openApp(b, h, { token: 't' });
    await batch(p, Array.from({ length: 110 }, (x, i) => `many/${String(i + 1).padStart(3, '0')}.html`), 90000);
    await p.locator('.batch-mail').click(); await p.locator('.mail-rows > li').first().waitFor();
    const btn = p.locator('.mail-send'), sent = () => (fs.existsSync(path.join(work, 'outbox')) ? fs.readdirSync(path.join(work, 'outbox')).length : 0);
    await btn.click(); await L.until(async () => sent() >= 110, 120000); await p.waitForTimeout(4000);
    const st = await p.locator('.mail-rows .mail-row-status').allInnerTexts();
    L.check('5 110 emails sent: every row says «Στάλθηκε»', sent() === 110 && st.filter((x) => x === 'Στάλθηκε').length === 110, `${st.filter((x) => x === 'Στάλθηκε').length}`);
    await p.locator('.mail-all').click(); await p.waitForTimeout(400);
    L.check('5 … and «Όλοι» chooses nobody again', /Αποστολή 0 email/.test(await btn.innerText()) && (await btn.isDisabled()), await btn.innerText());
    // the dialog opened again: from the log of what was sent
    await p.getByRole('button', { name: 'Κλείσιμο' }).first().click(); await p.locator('.batch-mail').click(); await p.locator('.mail-rows > li').first().waitFor(); await p.locator('.mail-all').click(); await p.waitForTimeout(400);
    L.check('5 … nor when the dialog is opened again', /Αποστολή 0 email/.test(await btn.innerText()), await btn.innerText());
  },
  // the page refreshed in the middle of a save, two PCs
  async refreshed_mid_save(b) {
    const { p: [p, q], h: [hp], srv } = await office(b, 'f5', 47421, 2);
    let hit = 0; await p.context().route('http://127.0.0.1:47321/db/commit', async (r) => { hit++; await new Promise((z) => setTimeout(z, 4000)); await r.abort().catch(() => {}); });
    await uploadOnly(p, 'a_2026.html'); await L.until(async () => hit > 0, 15000, 50); await p.reload(); await p.waitForSelector('main.simple-app'); await p.context().unroute('http://127.0.0.1:47321/db/commit');
    const t0 = Date.now(), ok = await up(q, 'z_2026_11m.html', /Αποθηκεύτηκε στη βάση/, 60000);
    L.check('6 F5 in the middle of a save on PC 1: PC 2 saves at once', ok && Date.now() - t0 < 25000, `${Math.round((Date.now() - t0) / 1000)} s`);
    await tab(p, /Βάση/); await p.waitForTimeout(3000);
    L.check('7 what did not reach the SERVER is not shown as saved on PC 1', !(await clientsOf(p)).some((x) => /ΑΛΦΑ/.test(x)), (await clientsOf(p)).join(' / '));
    await tab(p, /Αναφορά/); L.check('7 the same file again is saved', await up(p, 'a_2026.html', /Αποθηκεύτηκε στη βάση/, 30000), await text(p, '.save-success'));
    await tab(q, /Βάση/); L.check('7 … and PC 2 sees it', !!(await L.until(async () => (await clientsOf(q)).some((x) => /ΑΛΦΑ/.test(x)), 15000)));
    // the SERVER did take it, the page went away before it learned so: it stays
    await p.context().route('http://127.0.0.1:47321/db/commit', async (r) => { await fetch(`http://127.0.0.1:${hp.port}/db/commit`, { method: 'POST', headers: { 'x-token': 't', 'Content-Type': 'application/octet-stream' }, body: r.request().postDataBuffer() }); hit = 9; await new Promise((z) => setTimeout(z, 4000)); await r.abort().catch(() => {}); });
    await tab(p, /Αναφορά/); await uploadOnly(p, 'e_2026_11m.html'); await L.until(async () => hit === 9, 15000, 50); await p.reload(); await p.waitForSelector('main.simple-app'); await p.context().unroute('http://127.0.0.1:47321/db/commit');
    await tab(p, /Βάση/); L.check('7 taken by the SERVER before F5: shown on PC 1', !!(await L.until(async () => (await clientsOf(p)).some((x) => /ΕΨΙΛΟΝ/.test(x)), 15000)));
    const l = logLines(srv).map((x) => JSON.parse(x)), ids = l.flatMap((x) => x.ops.filter((o) => o.t === 'r').map((o) => o.id));
    L.check('7 one record for each file on the SERVER', ids.length === 3 && new Set(ids).size === 3, String(ids.length));
  },
  // a record that V26 had left only in this browser's copy goes to the SERVER
  async left_by_v26(b) {
    const { p: [p], srv } = await office(b, 'left', 47431); await up(p, 'z_2026_11m.html', /Αποθηκεύτηκε/); await up(p, 'a_2026.html', /Αποθηκεύτηκε/);
    const n = logLines(srv).length;
    // as V26 left it: in the copy, with its file, without a place on the SERVER
    await p.evaluate(() => new Promise((res) => {
      const q = indexedDB.open('oikonomiko-report-shared-cache-v1'); q.onsuccess = () => {
        const tx = q.result.transaction(['records', 'files', 'clients', 'meta'], 'readwrite'), rs = tx.objectStore('records'), g = rs.getAll(), m = tx.objectStore('meta').get('state');
        g.onsuccess = () => { const { $path, $op, $file, $fileName, $fileType, ...r } = g.result.find((x) => /a_2026/.test(x.sourceName)); r.id = 'left-by-v26'; r.from = '2026-02-01'; r.snapshot.data.from = '2026-02-01'; rs.put(r); tx.objectStore('files').put({ id: r.id, name: 'a_2026.html', type: 'text/html', blob: new Blob(['<html>x</html>']) }); };
        m.onsuccess = () => { const { whole, ...s } = m.result; tx.objectStore('meta').put(s, 'state'); };
        tx.oncomplete = () => { q.result.close(); res(); };
      };
    }));
    await p.reload(); await p.waitForSelector('main.simple-app');
    const got = await L.until(async () => logLines(srv).length > n && logLines(srv).some((x) => /2026-02-01/.test(x)), 20000);
    L.check('7 a record left only on this PC by V26 reaches the SERVER', !!got, `${n} -> ${logLines(srv).length}`);
    await p.waitForTimeout(1500); const r = await store(p, 'records', 'oikonomiko-report-shared-cache-v1');
    L.check('7 … once, and nothing else changed', r.length === 3 && r.every((x) => x.$path) && r.filter((x) => x.from === '2026-02-01').length === 1 && logLines(srv).length === n + 1, String(r.length));
  },
  // the SERVER stops answering in the middle of a save, and comes back
  async server_mid_save(b) {
    const { p: [p, q], h: [h] } = await office(b, 'drop', 47441, 2);
    fs.writeFileSync(path.join(h.work, 'FAIL_DB_AT_LOCK'), ''); await uploadOnly(p, 'a_2026.html');
    L.check('6 the SERVER stops in the middle of a save: said', !!(await L.until(async () => /δεν είναι προσβάσιμος/.test(await text(p, '.final-panel .inline-error')), 20000)));
    fs.unlinkSync(path.join(h.work, 'FAIL_DB')); const t0 = Date.now();
    const ok = await up(q, 'z_2026_11m.html', /Αποθηκεύτηκε στη βάση/, 60000);
    L.check('6 … it answers again: PC 2 saves soon', ok && Date.now() - t0 < 30000, `${Math.round((Date.now() - t0) / 1000)} s`);
  },
  // a lock whose number nobody knows (the page went away before the answer)
  async lock_unknown(b) {
    const { p: [p], h: [h] } = await office(b, 'nobody', 47451);
    const r = await (await fetch(`http://127.0.0.1:${h.port}/db/lock`, { method: 'POST', headers: { 'x-token': 't', 'Content-Type': 'application/json' }, body: '{}' })).json();
    const t0 = Date.now(), ok = await up(p, 'z_2026_11m.html', /Αποθηκεύτηκε στη βάση/, 118000);
    L.check('6 a lock left without its number is released by itself', !!r.lockId && ok, `${Math.round((Date.now() - t0) / 1000)} s`);
  },
  // two windows of the same browser save at the same time
  async two_windows(b) {
    const { p: [p], srv } = await office(b, 'windows', 47461); const q = await p.context().newPage(); await q.goto(p.url()); await q.waitForSelector('main.simple-app');
    const r = await Promise.all([up(p, 'a_2026.html', /Αποθηκεύτηκε/, 30000), up(q, 'z_2026_11m.html', /Αποθηκεύτηκε/, 30000)]);
    L.check('6 two windows saving together: both saved', r[0] && r[1] && logLines(srv).filter((x) => /"t":"r"/.test(x)).length === 2);
    L.check('6 … nothing left behind', await p.evaluate(() => localStorage.getItem('oikonomiko-report-db-held-v1')) === null);
  },
  // a backup of more than 64 MB, and the losses typed
  async restore(b) {
    let p = await L.openApp(b, null, { clock: CLOCK });
    await batch(p, ['a_2026.html', 'a_2025.html', 'z_2025_full.html']); await tab(p, /Αναφορά/); await up(p, 'e_2026_11m.html', /ΕΨΙΛΟΝ/);
    await p.getByLabel('Ζημιές προηγούμενου έτους').fill('1234,56'); await p.waitForTimeout(300); await gen(p); await p.waitForTimeout(800);
    await p.locator('.db-open').click(); const [d] = await Promise.all([p.waitForEvent('download'), p.locator('.db-backup-save').click()]);
    const f = path.join(W, 'backup.zip'), big = path.join(W, 'big.zip'); await d.saveAs(f); await p.context().close();
    execFileSync('python3', ['-I', '-c', `import zipfile, sys
a = zipfile.ZipFile(sys.argv[1]); o = zipfile.ZipFile(sys.argv[2], 'w', zipfile.ZIP_STORED)
for n in a.namelist():
    x = a.read(n); o.writestr(n, x if n.endswith('.json') else x + b' ' * (20 * 1024 * 1024))
o.close()`, f, big]);
    const { p: [s], srv } = await office(b, 'restore', 47471);
    await s.locator('input[accept*=".zip"]').setInputFiles(big); await s.getByRole('button', { name: 'Προσθήκη στη βάση' }).click({ timeout: 20000 });
    await L.until(async () => /Προστέθηκαν/.test(await text(s, '.offline-message')) || (await text(s, '.offline-tools > .inline-error')), 60000);
    const m = await text(s, '.offline-message');
    L.check('8 a backup of 80 MB goes into the shared database', /Προστέθηκαν 3 πελάτες και 4 εγγραφές/.test(m), m || await text(s, '.offline-tools > .inline-error'));
    const cs = await store(s, 'clients', 'oikonomiko-report-shared-cache-v1');
    L.check('9 the loss typed for the client came back', cs.find((c) => c.taxId === '900000005')?.tax?.loss?.[2026] === 1234.56, JSON.stringify(cs.find((c) => c.taxId === '900000005')?.tax));
    const fl = (await store(s, 'records', 'oikonomiko-report-shared-cache-v1')).map((r) => r.$file);
    L.check('8 … with all its files', fl.length === 4 && fl.every((x) => x && fs.statSync(path.join(srv, 'Οικονομικό Report - κοινή βάση', x)).size > 20 * 1024 * 1024));
    await s.context().close();
    // into a database that has the client, with another loss for the same year: what is there stays
    p = await L.openApp(b, null, { clock: CLOCK }); await up(p, 'e_2026_11m.html', /ΕΨΙΛΟΝ/); await p.getByLabel('Ζημιές προηγούμενου έτους').fill('77'); await p.waitForTimeout(300); await gen(p); await p.waitForTimeout(800);
    await p.locator('input[accept*=".zip"]').setInputFiles(f); await p.getByRole('button', { name: 'Προσθήκη στη βάση' }).click(); await L.until(async () => /Προστέθηκαν/.test(await text(p, '.offline-message')));
    L.check('9 a loss that is in the database already stays', (await store(p, 'clients')).find((c) => c.taxId === '900000005').tax.loss[2026] === 77);
  },
  // the database and the file disagree: the amount typed is the answer
  async conflict_answered(b) {
    const p = await L.openApp(b, null, { clock: CLOCK });
    await up(p, 'e_2025_full.html', /2025/); await up(p, 'e_2026_11m_4000.html', /2026/);
    L.check('10 different amounts stop the report', /διαφορετικές ζημιές/.test(await text(p, '.validation')));
    await p.getByLabel('Ζημιές προηγούμενου έτους').fill('4000'); await p.waitForTimeout(300); await gen(p); await p.waitForTimeout(900);
    await p.reload(); await p.waitForSelector('main.simple-app'); await tab(p, /Βάση/); await open(p, '30/11/2026'); await enableTax(p);
    L.check('10 typed once: not asked again', !(await text(p, '.validation')) && /4\.000,00.*20\.000,00/.test(await text(p, '.tax-note')), await text(p, '.tax-note'));
    let t = await batch(p, ['e_2026_11m_4000.html']); L.check('10 … «Μαζικές» makes the report', /ζημιές προηγούμενου έτους 4\.000,00/.test(t));
    // another amount appears later: asked again
    t = await batch(p, ['e_2025_full_fixed.html']); await tab(p, /Βάση/); await open(p, '30/11/2026'); await enableTax(p);
    L.check('10 … a new amount in the database: asked again', /διαφορετικές ζημιές.*3\.000,00/.test(await text(p, '.validation')), (await text(p, '.validation')).slice(0, 160));
  },
  // name, ΑΦΜ or period changed on the screen
  async comparison_kept(b) {
    const p = await L.openApp(b, null, { clock: CLOCK });
    await up(p, ['a_2026.html', 'a_2025.html'], /ΑΛΦΑ/); const has = async () => /210\.000,00/.test(await gen(p));
    L.check('11 compared', await has());
    await p.getByLabel('Επωνυμία').first().fill('ΔΟΚΙΜΗ ΑΛΦΑ Α.Ε.'); await p.waitForTimeout(300); L.check('11 the name corrected: still compared', await has());
    await p.getByLabel('Έως').first().fill('2026-08-31'); await p.waitForTimeout(300); L.check('11 another period: not compared', !(await has()));
    await p.getByRole('button', { name: 'Επαναφορά' }).first().click(); await p.waitForTimeout(400); L.check('11 «Επαναφορά»: compared again', await has());
    await p.getByText('ΑΦΜ, εγκαταστάσεις & μνήμη πελάτη').click(); await p.getByLabel('ΑΦΜ (προαιρετικό)').fill('900000099'); await p.waitForTimeout(300);
    L.check('11 the ΑΦΜ of another client: not compared', !(await has()));
  },
  // this year's 11 months with last year's whole year
  async two_periods(b) {
    const p = await L.openApp(b, null, { clock: CLOCK });
    await up(p, 'e_2025_11m.html', /2025/); await up(p, ['e_2026_11m.html', 'e_2025_full.html'], /2026/); await p.waitForTimeout(800);
    const g = await gen(p);
    L.check('12 last year\'s 11 months found in the database', /55\.000,00/.test(g) && !/Χωρίς σύγκριση/.test(await text(p, '.upload-description')) && /5\.000,00/.test(await text(p, '.tax-note')), await text(p, '.upload-description small'));
    await p.reload(); await p.waitForSelector('main.simple-app'); await up(p, ['z_2026_11m.html', 'z_2025_full.html'], /ΖΗΤΑ/); await p.waitForTimeout(800);
    L.check('12 not in the database: said as before', /Χωρίς σύγκριση: το z_2025_full\.html δεν είναι η ίδια περίοδος/.test(await text(p, '.upload-description small')), await text(p, '.upload-description small'));
  },
  // the email next to a negative taxable result
  async email_text(b) {
    const h = await L.helper(path.join(W, 'email'), 47481, PC), p = await L.openApp(b, h, { token: 't', clock: CLOCK });
    await up(p, 'e_2026_11m.html', /2026/); const body = async (loss) => {
      await p.getByLabel('Ζημιές προηγούμενου έτους').fill(loss); await p.waitForTimeout(300); await gen(p); await p.locator('.report-mail').click(); await p.locator('.mail-dialog textarea').waitFor({ timeout: 10000 });
      const t = (await p.locator('.mail-dialog textarea').inputValue()).replace(/\u00a0/g, ' '); await p.getByRole('button', { name: 'Ακύρωση' }).click(); return t; };
    let t = await body('30000');
    L.check('13 taxable result −6.000: said, without 22%', /συμψηφισμό των ζημιών του προηγούμενου έτους \(30\.000,00 €\), είναι ζημιές 6\.000,00 €\./.test(t) && !/22%/.test(t), t.split('\n').filter((x) => /φορολογητ/.test(x)).join(' '));
    t = await body('5000'); L.check('13 taxable result 19.000: said, with 22%', /\(5\.000,00 €\), είναι κέρδη 19\.000,00 €\. Τα φορολογητέα κέρδη .* 22%/.test(t));
    t = await body('0'); L.check('13 no losses: the text of before', !/συμψηφισμό/.test(t) && /\n\nΤα φορολογητέα κέρδη .* 22%/.test(t));
  },
  // last year's file without payroll
  async no_payroll(b) {
    const p = await L.openApp(b, null, { clock: CLOCK }), row = (g, k) => (g.match(new RegExp(k + '[^\\n]*\\t[^\\n]*')) || [''])[0].replace(/\t/g, ';');
    await up(p, 'n_2025_nopay.html', /2025/); const t = await batch(p, ['n_2026.html']);
    await p.locator('.batch-reports li', { hasText: 'ΔΟΚΙΜΗ ΝΙ' }).getByRole('button', { name: 'Άνοιγμα' }).click(); await p.waitForSelector('.report-editor'); await p.waitForTimeout(600); const g1 = await gen(p);
    await tab(p, /Βάση/); await open(p, '30/06/2026'); const g2 = await gen(p);
    L.check('14 the same amounts from «Μαζικές» and from «Άνοιγμα»', !!row(g1, 'Λοιπά έξοδα') && row(g1, 'Λοιπά έξοδα') === row(g2, 'Λοιπά έξοδα') && row(g1, 'Μισθοδοσία') === row(g2, 'Μισθοδοσία') && /9\.000,00/.test(g1), row(g1, 'Λοιπά έξοδα'));
    L.check('14 … said in the list', /δεν βρέθηκε μισθοδοσία· στη σύγκριση λογίστηκε 0/.test(t), (t.match(/με σύγκριση[^\n]*/) || [''])[0]);
  },
  // a dash in the payroll of an HTML file, spaces in the ΑΦΜ, February of a leap year
  async small_inputs(b) {
    let p = await L.openApp(b, null, { clock: CLOCK }); await up(p, 'l_dash.html', /ΛΑΜΔΑ/);
    L.check('15 a dash in the payroll is 0', !(await text(p, '.validation')), await text(p, '.validation'));
    await p.getByText('ΑΦΜ, εγκαταστάσεις & μνήμη πελάτη').click(); await p.getByLabel('ΑΦΜ (προαιρετικό)').fill('900 000 011 '); await p.waitForTimeout(300);
    await p.getByRole('button', { name: /στη βάση$/ }).click(); await p.waitForTimeout(1000);
    L.check('16 an ΑΦΜ with spaces is saved', /Αποθηκεύτηκε στη βάση/.test(await text(p, '.final-panel .save-success')) && !(await text(p, '.final-panel .inline-error')), await text(p, '.final-panel .inline-error'));
    await p.getByLabel('Εγκαταστάσεις').fill('Χ'.repeat(400)); await p.getByRole('button', { name: /στη βάση$/ }).click(); await p.waitForTimeout(800);
    L.check('16 an error in words', /«Εγκαταστάσεις»/.test(await text(p, '.final-panel .inline-error')) && !/too_big/.test(await text(p, '.final-panel .inline-error')), await text(p, '.final-panel .inline-error'));
    await p.context().close();
    p = await L.openApp(b, null, { clock: '2029-03-10T10:00:00+02:00' }); const t = await batch(p, ['m_2029.html', 'm_2028.html']);
    L.check('17 «Μαζικές»: 28/02/2029 against 29/02/2028', /με σύγκριση με πέρυσι/.test(t), (t.match(/2029 ·[^\n]*|2029 - [^\n]*/) || [''])[0]);
  },
  // two PCs with «Email» open at the same time
  async v28_templates(b) {
    const { p: [A, B] } = await office(b, 'tpl', 47495, 2), asked = [];
    for (const p of [A, B]) { p.on('dialog', (d) => asked.push(d.message())); }
    const show = async (p) => { await p.locator('.mail-open').click(); await p.locator('.mail-tpl-bar').waitFor(); }, fld = (p, n) => p.locator('.mail-dialog').getByLabel(n, { exact: true }).first();
    const names = (p) => p.locator('.mail-tpl-bar select option').allInnerTexts(), shut = (p) => p.getByRole('button', { name: 'Κλείσιμο' }).last().click();
    const save = async (p) => { await p.getByRole('button', { name: 'Αποθήκευση προτύπων' }).click(); await L.until(async () => /αποθηκεύτηκαν/.test(await p.locator('.mail-dialog').innerText()), 15000); };
    await show(A); await fld(A, 'Θέμα').fill('Πρώτο θέμα'); await save(A); await show(B); // B: what A saved
    await A.getByRole('button', { name: 'Νέο πρότυπο' }).click(); await fld(A, 'Όνομα προτύπου').fill('Του Α'); await save(A);
    await B.getByRole('button', { name: 'Νέο πρότυπο' }).click(); await fld(B, 'Όνομα προτύπου').fill('Του Β'); await save(B);
    L.check('v28 a template of A and one of B, saved one after the other: both stay', (await names(B)).sort().join() === 'Οικονομική εικόνα,Του Α,Του Β', (await names(B)).join());
    await shut(A); await A.locator('.mail-overlay').waitFor({ state: 'detached' }); await show(A); await fld(A, 'Πρότυπο').selectOption({ label: 'Οικονομική εικόνα' }).catch(() => {});
    L.check('v28 … on the other PC too', (await names(A)).sort().join() === 'Οικονομική εικόνα,Του Α,Του Β', (await names(A)).join());
    // A changes the first, B (window opened before) deletes its own: the change of A stays, the deleted one goes
    await A.locator('.mail-tpl-bar select').selectOption({ label: 'Οικονομική εικόνα' }); await fld(A, 'Θέμα').fill('Θέμα του Α'); await save(A);
    await B.locator('.mail-tpl-bar select').selectOption({ label: 'Του Β' }); await B.getByRole('button', { name: 'Διαγραφή προτύπου' }).click(); await save(B);
    await B.locator('.mail-tpl-bar select').selectOption({ label: 'Οικονομική εικόνα' });
    L.check('v28 the change of A stays, what B deleted is gone', (await fld(B, 'Θέμα').inputValue()) === 'Θέμα του Α' && (await names(B)).sort().join() === 'Οικονομική εικόνα,Του Α', (await names(B)).join() + ' · ' + (await fld(B, 'Θέμα').inputValue()));
    // closed without saving
    asked.length = 0; await shut(B); await B.locator('.mail-overlay').waitFor({ state: 'detached' }); L.check('v28 nothing changed: closes without a question', asked.length === 0);
    await show(B); await fld(B, 'Θέμα').fill('Μισή αλλαγή'); await B.keyboard.press('Escape'); await B.waitForTimeout(400);
    L.check('v28 a template changed and not saved: asked before it closes', asked.length === 1 && /πρότυπα/.test(asked[0]), asked[0] || '');
  },
  // a file that was not downloaded to its end; the words of the email after a year with a loss
  async v28_words(b) {
    const h = await L.helper(path.join(W, 'words'), 47498, PC), p = await L.openApp(b, h, { token: 't', clock: CLOCK });
    for (const f of [['broken.pdf'], ['broken.xlsx'], ['a_2026.html', 'broken.pdf']]) {
      await p.setInputFiles('input[aria-label="Επιλογή λογιστικού αρχείου"]', f.map(file)); await L.until(async () => (await text(p, '.notice')).includes(f[f.length - 1]), 8000);
      L.check(`v28 ${f.join(' + ')}: said in Greek`, /δεν διαβάζεται· μάλλον είναι χαλασμένο/.test(await text(p, '.notice')), (await text(p, '.notice')).split('\n').pop());
    }
    await up(p, ['v_2026.html', 'v_2025.html'], /ΒΗΤΑ/); await gen(p); await p.locator('.report-mail').click(); await p.locator('.mail-dialog textarea').waitFor({ timeout: 10000 });
    const t = (await p.locator('.mail-dialog textarea').inputValue()).replace(/\u00a0/g, ' ');
    L.check('v28 the email: έναντι ζημιών', /σε κέρδη 15\.000,00 € φέτος, έναντι ζημιών 4\.000,00 € πέρυσι/.test(t), (t.match(/Συνολικά[^\n]*/) || [''])[0]);
  },
};

(async () => {
  const names = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(CASES), b = await L.browser(), t0 = Date.now();
  let i = 0;
  await Promise.all(Array.from({ length: 4 }, async () => {
    while (i < names.length) {
      const n = names[i++], t1 = Date.now();
      try { await CASES[n](b); } catch (e) { L.check(`${n}: ran to its end`, false, e.message.split('\n')[0]); }
      L.log(`     (${n}: ${Math.round((Date.now() - t1) / 1000)} s)`);
    }
  }));
  L.log(`${Math.round((Date.now() - t0) / 1000)} s`);
  await L.done(b);
})();
