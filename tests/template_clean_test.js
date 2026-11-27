// A template changed by hand (here in the settings of the helper, as it could be in the shared folder) with a script in
// it: when «Email» shows it in the editor nothing runs, and the text and the bold stay.
// usage: node tests/template_clean_test.js
const path = require('path'); const fs = require('fs'); const os = require('os');
const L = require('./lib');
const W = fs.mkdtempSync(path.join(os.tmpdir(), 'tpl-'));
(async () => {
  const work = path.join(W, 'h'); fs.mkdirSync(work, { recursive: true });
  const html = 'Κείμενο <img src="x" onerror="window.__pwn=1"><b onmouseover="window.__pwn=2">έντονα</b><svg onload="window.__pwn=3"></svg>';
  fs.writeFileSync(path.join(work, 'settings.json'), JSON.stringify({ templates: [{ id: 'evil', name: 'Αλλαγμένο', subject: 'Θέμα', body: 'Κείμενο', html }] }));
  const h = await L.helper(work, 47321, { env: { MOCK_TOKEN: 'tt' }, keep: true });
  const b = await L.browser(), p = await L.openApp(b, h, { token: 'tt' });
  await p.getByRole('button', { name: 'Email', exact: true }).click(); await p.locator('.mail-tpl-bar').waitFor();
  await L.until(async () => (await p.locator('.mail-rich').count()) > 0, 10000); await p.locator('.mail-rich b').hover().catch(() => {}); await p.waitForTimeout(800);
  const box = await p.locator('.mail-rich').innerHTML().catch(() => ''), pwn = await p.evaluate(() => window.__pwn || 0);
  L.check('nothing of the script ran', pwn === 0, `pwn ${pwn}`);
  L.check('the text and the bold stay, the handlers are gone', /Κείμενο/.test(box) && /<b>έντονα<\/b>/.test(box) && !/onerror|onmouseover|onload|<svg/.test(box), box.slice(0, 140));
  await L.done(b);
})();
