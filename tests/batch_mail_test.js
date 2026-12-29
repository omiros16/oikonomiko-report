// «Μαζικές αναφορές» → «Αποστολή email» (without a shared database: the helper keeps the client emails):
// one email per client through the queue, each with its own PDF; the emails typed are kept for the clients;
// «Προσθήκη στο πρόχειρο» puts them in the Drafts instead.
// usage: node tests/batch_mail_test.js
const path = require('path'); const fs = require('fs'); const os = require('os');
const L = require('./lib');
const W = fs.mkdtempSync(path.join(os.tmpdir(), 'batch-'));
const files = (h, d) => (fs.existsSync(path.join(h.work, d)) ? fs.readdirSync(path.join(h.work, d)).sort().map(n => path.join(h.work, d, n)) : []);
(async () => {
  const h = await L.helper(path.join(W, 'h'), 47321, { env: { MOCK_TOKEN: 'tt' } });
  const b = await L.browser(), dialogs = [];
  const p = await L.openApp(b, h, { token: 'tt', dialogs });
  await p.getByRole('tab', { name: /Βάση δεδομένων/ }).click();
  await p.locator('.batch-reports input[type=file]').setInputFiles(['900000001_2026.html', '900000001_2025.html', '900000002_2026_Q1.html', '900000002_2025_Q1.html'].map(f => path.join(L.FIX, f)));
  await p.locator('.batch-reports h3').first().waitFor({ timeout: 120000 }); await p.waitForTimeout(600);
  await p.locator('.batch-mail').click(); await p.locator('.mail-rows > li').first().waitFor();
  const n = await p.locator('.mail-rows > li').count();
  L.check('two clients in the window', n === 2, String(n));
  for (let i = 0; i < n; i++) {
    const li = p.locator('.mail-rows > li').nth(i), inp = li.locator('input[aria-label^="Email για"]');
    await inp.fill(`pelatis${i + 1}@example.com`); await inp.blur();
    const cb = li.locator('button[role=checkbox]'); (await cb.getAttribute('aria-checked')) !== 'true' && (await cb.click());
  }
  await p.waitForTimeout(800);
  const kept = await L.until(async () => { const s = JSON.parse(fs.readFileSync(path.join(h.work, 'settings.json'), 'utf8')); return Object.values(s.recipients || {}).length === 2 && s.recipients; }, 10000);
  L.check('the emails typed are kept for the clients (by the helper, no shared database)', !!kept && kept['900000001']?.to === 'pelatis1@example.com', JSON.stringify(kept));
  L.check('«Αποθηκεύτηκε» on both rows', (await p.locator('.mail-row-status', { hasText: 'Αποθηκεύτηκε' }).count()) === 2);
  // «Αποστολή»: through the queue, one email each, with its own PDF
  await p.locator('.mail-send').click();
  const out = await L.until(async () => files(h, 'outbox').length === 2 && files(h, 'outbox'), 60000);
  const ms = (out || []).map(f => L.eml(f));
  L.check('asked before sending, and the window says the queue', dialogs.some(d => /Θα μπουν στην ουρά αποστολής 2 email/.test(d)) && /Μπήκαν 2 email στην ουρά/.test(await p.locator('.mail-dialog .mail-ok').innerText()));
  L.check('two emails, each to its client with its own PDF', ms.length === 2 && ms.map(m => m.to).sort().join() === 'pelatis1@example.com,pelatis2@example.com'
    && ms.every(m => m.att.length === 1 && /\.pdf$/.test(m.att[0].name)) && new Set(ms.map(m => m.att[0].name)).size === 2, ms.map(m => m.to + ' ' + m.att.map(a => a.name)).join(' | '));
  L.check('the text of each email has its client', ms.every(m => /ΔΟΚΙΜΗ (ΑΛΦΑ|ΒΗΤΑ)/.test(m.subject) && !/\{[^}]+\}/.test(m.text + m.subject)));
  await p.getByRole('button', { name: 'Κλείσιμο' }).first().click();
  // «Προσθήκη στο πρόχειρο»: the same through the queue, into the Drafts
  await p.locator('.batch-drafts').click(); await p.locator('.mail-rows > li').first().waitFor(); await p.waitForTimeout(500);
  L.check('No send action in drafts', await p.locator('.mail-dialog .mail-send').count() === 0);
  for (let i = 0; i < n; i++) { const cb = p.locator('.mail-rows > li').nth(i).locator('button[role=checkbox]'); (await cb.getAttribute('aria-checked')) !== 'true' && (await cb.click()); }
  await p.locator('.mail-draft-all').click();
  const dr = await L.until(async () => files(h, 'drafts').length === 2 && files(h, 'drafts'), 60000);
  L.check('«Προσθήκη στο πρόχειρο»: two drafts, nothing more sent', !!dr && files(h, 'outbox').length === 2);
  await L.done(b);
})();
