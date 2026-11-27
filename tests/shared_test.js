// Two PCs on one shared database, each with its helper, the application opened as a file as in the office:
//  - «Κοινή βάση»: the code of the Windows popup, the folder, connected; a file uploaded on A is on B
//  - a client email typed while the SERVER does not answer is kept (also after the window is closed) and written
//    when the SERVER answers again: within a minute with the window open, at once when it opens again
//  - a template with a logo saved on A is on B and B's email leaves with it (cid + PDF)
//  - a template changed by hand in the shared folder (a script in it) runs nothing when it is opened
// usage: node tests/shared_test.js
const path = require('path'); const fs = require('fs'); const os = require('os');
const L = require('./lib');
const W = fs.mkdtempSync(path.join(os.tmpdir(), 'shared-')), SERVER = path.join(W, 'server');
const ROOT = '\\\\SERVER\\d2\\Οικονομικό Report - κοινή βάση', DBDIR = path.join(SERVER, 'Οικονομικό Report - κοινή βάση');
const PEND = 'oikonomiko-report-mail-pending-v2';
const greenDot = (p) => L.until(async () => (await p.locator('.db-open.db-ok').count()) > 0, 60000);
const latestMail = () => {
  const lines = fs.readFileSync(path.join(DBDIR, 'changes.log'), 'utf8').split('\n').filter(Boolean).map(l => JSON.parse(l));
  const m = lines.flatMap(l => l.ops).filter(o => o.t === 'm').pop();
  return m ? JSON.parse(fs.readFileSync(path.join(DBDIR, m.p), 'utf8')) : null;
};
const connect = async (p) => {
  await p.locator('.db-root').fill(ROOT); await p.locator('.db-connect').click();
  await p.locator('.mail-dialog .save-success').waitFor({ timeout: 60000 }); await p.getByRole('button', { name: 'Εντάξει' }).click();
  await p.waitForSelector('main.simple-app');
};
(async () => {
  fs.mkdirSync(SERVER, { recursive: true });
  const hA = await L.helper(path.join(W, 'A'), 47321, { server: SERVER });
  const hB = await L.helper(path.join(W, 'B'), 47322, { server: SERVER, env: { MOCK_TOKEN: 'tb' } });
  const b = await L.browser();
  // 1) A, the first time: «Κοινή βάση» asks the code of the Windows popup, then the folder
  const A = await L.openApp(b, hA);
  await A.locator('.db-open').click(); await A.getByLabel('Κωδικός σύνδεσης').waitFor({ timeout: 15000 });
  if (!(await L.until(async () => fs.existsSync(path.join(hA.work, 'code.txt')), 5000))) await A.getByRole('button', { name: 'Εμφάνιση κωδικού ξανά' }).click();
  await L.until(async () => fs.existsSync(path.join(hA.work, 'code.txt')));
  await A.getByLabel('Κωδικός σύνδεσης').fill(hA.code()); await A.getByRole('button', { name: 'Σύνδεση', exact: true }).click();
  await connect(A);
  L.check('A: connected to the shared folder', !!(await greenDot(A)) && fs.existsSync(path.join(DBDIR, 'oikonomiko-report-db.json')));
  // 2) B: paired before
  const B = await L.openApp(b, hB, { token: 'tb' });
  await B.locator('.db-open').click(); await connect(B);
  L.check('B: connected', !!(await greenDot(B)));
  // 3) a file uploaded on A is on B
  await L.upload(A, ['900000001_2026.html', '900000001_2025.html']);
  await L.until(async () => /στη βάση/.test(await A.locator('.save-success').innerText()), 30000);
  await B.getByRole('tab', { name: /Βάση δεδομένων/ }).click();
  const seen = await L.until(async () => (await B.locator('.client-picker select option').allInnerTexts()).some(t => t.includes('900000001')), 40000);
  L.check('B sees the client uploaded on A', !!seen);
  // 4) a client email typed while the SERVER does not answer
  await A.getByRole('tab', { name: 'Αναφορά', exact: true }).click();
  await A.locator('label.confirm button[role=checkbox]').click(); await A.locator('button.generate-button').click(); await A.waitForSelector('#final-report');
  const typeOff = async (to) => {
    await A.getByRole('button', { name: 'Αποστολή email' }).click(); await A.locator('.mail-dialog .mail-attach').waitFor({ timeout: 30000 });
    fs.writeFileSync(path.join(hA.work, 'FAIL_DB'), '');  // the SERVER stops answering while the window is open
    await A.getByLabel('Προς').fill(to); await A.getByLabel('Θέμα').click(); await A.waitForTimeout(3000);
    const pend = await A.evaluate((k) => localStorage.getItem(k) || '', PEND);
    await A.getByRole('button', { name: 'Ακύρωση' }).click();
    fs.rmSync(path.join(hA.work, 'FAIL_DB'), { force: true });  // the SERVER answers again
    return pend;
  };
  const gone = async () => !!(await L.until(async () => !(await A.evaluate((k) => localStorage.getItem(k), PEND)), 10000));
  //  a) the window stays open: written at the next try, within a minute
  let pend = await typeOff('alfa-proti@example.com');
  L.check('SERVER off: the email waits in this browser', /"900000001":\{"to":"alfa-proti@example\.com"/.test(pend), pend.slice(0, 120));
  L.check('SERVER back, window open: written within a minute', !!(await L.until(async () => latestMail()?.recipients?.['900000001']?.to === 'alfa-proti@example.com', 80000, 1000)));
  L.check('… and no longer waits', await gone());
  //  b) the window is closed meanwhile: written as soon as the application opens again
  pend = await typeOff('alfa-logistirio@example.com');
  L.check('SERVER off again: the new email waits', /"900000001":\{"to":"alfa-logistirio@example\.com"/.test(pend), pend.slice(0, 120));
  await A.reload(); await A.waitForSelector('main.simple-app');
  L.check('application opened again: written at once', !!(await L.until(async () => latestMail()?.recipients?.['900000001']?.to === 'alfa-logistirio@example.com', 30000)));
  L.check('… and no longer waits', await gone());
  // 5) a template with the logo, saved on A, is on B
  const jpg = path.join(W, 'logo.jpg');
  fs.writeFileSync(jpg, Buffer.from(await A.evaluate(() => { const c = document.createElement('canvas'); c.width = c.height = 238; const g = c.getContext('2d'); g.fillStyle = '#22303e'; g.fillRect(0, 0, 238, 238); return c.toDataURL('image/jpeg', 0.9).split(',')[1]; }), 'base64'));
  await A.getByRole('button', { name: 'Email', exact: true }).click(); await A.locator('.mail-tpl-bar').waitFor();
  await A.setInputFiles('input[aria-label="Εικόνα προτύπου"]', jpg); await A.locator('.mail-rich img').waitFor();
  await A.getByRole('button', { name: 'Αποθήκευση προτύπων' }).click(); await A.locator('.mail-ok').waitFor(); await A.getByRole('button', { name: 'Κλείσιμο' }).first().click();
  await B.getByRole('button', { name: 'Email', exact: true }).click(); await B.locator('.mail-tpl-bar').waitFor();
  const onB = await L.until(async () => (await B.locator('.mail-rich img').count()) > 0, 10000);
  L.check('B: the template with the logo (100 px)', !!onB && (await B.locator('.mail-rich img').getAttribute('width')) === '100');
  await B.getByRole('button', { name: 'Κλείσιμο' }).first().click();
  // 6) B sends the report: the email leaves with the logo inside and the PDF; the address saved on A is there
  await B.getByRole('tab', { name: 'Αναφορά', exact: true }).click();
  await L.upload(B, ['900000001_2026.html']); await B.waitForTimeout(1500);
  await B.locator('label.confirm button[role=checkbox]').click(); await B.locator('button.generate-button').click(); await B.waitForSelector('#final-report');
  await B.getByRole('button', { name: 'Αποστολή email' }).click(); await B.locator('.mail-dialog .mail-rich').waitFor({ timeout: 30000 });
  L.check('B: the email typed on A while the SERVER was off is there', (await B.getByLabel('Προς').inputValue()) === 'alfa-logistirio@example.com');
  await B.locator('.mail-send').click(); await B.locator('.mail-dialog').waitFor({ state: 'detached' });
  const f = await L.until(async () => { const d = path.join(hB.work, 'outbox'); const l = fs.existsSync(d) ? fs.readdirSync(d) : []; return l.length && path.join(d, l[0]); }, 30000);
  const m = f && L.eml(f, jpg);
  L.check('the email: text + html, the logo inside (cid), the PDF attached', !!m && m.tree.join('|') === 'multipart/mixed|multipart/alternative|text/plain|multipart/related|text/html|image/jpeg|application/pdf' && m.refs.length === 1 && m.cids[m.refs[0]]?.same === true && m.att.length === 1, m && m.tree.join('|'));
  // 7) a template changed by hand in the shared folder, with a script in it: opened on B, nothing runs
  const evil = { templates: [{ id: 'evil', name: 'Αλλαγμένο', subject: 'Θέμα', body: 'Κείμενο', html: 'Κείμενο <img src="x" onerror="window.__pwn=1"><b onmouseover="window.__pwn=2">έντονα</b>' }], recipients: latestMail().recipients };
  fs.mkdirSync(path.join(DBDIR, 'm'), { recursive: true }); fs.writeFileSync(path.join(DBDIR, 'm', 'evil.json'), JSON.stringify(evil));
  fs.appendFileSync(path.join(DBDIR, 'changes.log'), JSON.stringify({ v: 1, at: new Date().toISOString(), pc: 'X', k: 'x', ops: [{ t: 'm', p: 'm/evil.json' }] }) + '\n');
  await B.getByRole('button', { name: 'Email', exact: true }).click(); await B.locator('.mail-tpl-bar').waitFor();
  await L.until(async () => (await B.locator('.mail-rich').count()) > 0, 10000); await B.waitForTimeout(800);
  const box = await B.locator('.mail-rich').innerHTML().catch(() => ''), pwn = await B.evaluate(() => window.__pwn || 0);
  L.check('a script put by hand in a template of the shared folder: not run, taken out', pwn === 0 && /έντονα/.test(box) && !/onerror|onmouseover/.test(box), `pwn ${pwn} · ${box.slice(0, 120)}`);
  // 8) two windows of the application on A, the SERVER off. The first window keeps an older email and tries again
  //    every minute; the second gets the newer one later. The SERVER answers again between the tries: the second window
  //    writes first, the first one after it, and it must not write its older email over the newer one.
  const A2 = await A.context().newPage(); await A2.goto(A.url()); await A2.waitForSelector('main.simple-app');
  const ready = async (p) => {
    await L.upload(p, ['900000001_2026.html']); await p.waitForTimeout(1500);
    await p.locator('label.confirm button[role=checkbox]').click(); await p.locator('button.generate-button').click(); await p.waitForSelector('#final-report');
    await p.getByRole('button', { name: 'Αποστολή email' }).click(); await p.locator('.mail-dialog .mail-attach').waitFor({ timeout: 30000 });
  };
  const type = async (p, to) => { await p.getByLabel('Προς').fill(to); await p.getByLabel('Θέμα').click(); await p.waitForTimeout(1500); await p.getByRole('button', { name: 'Ακύρωση' }).click(); };
  const at = (t0, s) => new Promise((r) => setTimeout(r, Math.max(0, t0 + s * 1000 - Date.now())));
  await ready(A); await ready(A2);
  fs.writeFileSync(path.join(hA.work, 'FAIL_DB'), '');
  const t0 = Date.now();
  await type(A, 'palio@example.com');           // fails; the first window tries again in about 60 s (fails) and 120 s
  await at(t0, 45); await type(A2, 'neo@example.com');  // fails; the second window tries again in about 105 s
  await at(t0, 75); fs.rmSync(path.join(hA.work, 'FAIL_DB'), { force: true });
  await at(t0, 140);
  L.check('two windows: the email typed last stays written, the older window does not write over it', latestMail()?.recipients?.['900000001']?.to === 'neo@example.com', latestMail()?.recipients?.['900000001']?.to);
  L.check('… and nothing waits in either window', !(await A.evaluate((k) => localStorage.getItem(k), PEND)) && !(await A2.evaluate((k) => localStorage.getItem(k), PEND)));
  await L.done(b);
})();
