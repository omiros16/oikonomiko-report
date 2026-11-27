// The screens of the new version are the same as those of V23, pixel for pixel: the same steps, the same clock, the same
// made-up clients, screenshots compared. For versions that must change nothing on the screen.
// usage: node tests/ui_same_test.js [OLD.html]        (default: app/Oikonomiko_Report V23.html against the newest app/)
const path = require('path'); const fs = require('fs'); const os = require('os');
const L = require('./lib');
const OLD = path.resolve(process.argv[2] || path.join(L.REPO, 'app', 'Oikonomiko_Report V23.html'));
const W = fs.mkdtempSync(path.join(os.tmpdir(), 'ui-')), CLOCK = '2026-10-30T10:00:00+02:00';
async function shots(b, app, tag) {
  // both from the same path: the folder suggested for the shared database comes from where the file is
  const at = path.join(W, 'app', 'Oikonomiko_Report.html'); fs.mkdirSync(path.dirname(at), { recursive: true }); fs.copyFileSync(app, at);
  const h = await L.helper(path.join(W, tag), 47321, { env: { MOCK_TOKEN: 'tt' } });
  const p = await L.openApp(b, h, { token: 'tt', clock: CLOCK, app: at }), out = {};
  const shot = async (n) => { await p.waitForTimeout(700); out[n] = await p.screenshot({ fullPage: true, animations: 'disabled', caret: 'hide' }); fs.writeFileSync(path.join(W, `${tag}-${n}.png`), out[n]); };
  await shot('1 start');
  await L.upload(p, ['900000001_2026.html', '900000001_2025.html']); await L.until(async () => /σύγκριση με πέρυσι/.test(await p.locator('.upload-description').innerText()));
  await shot('2 report editor');
  await p.locator('label.confirm button[role=checkbox]').click(); await p.locator('button.generate-button').click(); await p.waitForSelector('#final-report');
  await shot('3 report');
  await p.getByRole('button', { name: 'Αποστολή email' }).click(); await p.locator('.mail-dialog .mail-attach').waitFor({ timeout: 30000 });
  await shot('4 send email'); await p.getByRole('button', { name: 'Ακύρωση' }).click();
  await p.getByRole('button', { name: 'Email', exact: true }).click(); await p.locator('.mail-tpl-bar').waitFor();
  await shot('5 email settings'); await p.getByRole('button', { name: 'Κλείσιμο' }).first().click();
  await p.locator('.db-open').click(); await p.locator('.db-root').waitFor();
  await shot('6 shared database'); await p.getByRole('button', { name: 'Κλείσιμο' }).first().click();
  await p.getByRole('tab', { name: /Βάση δεδομένων/ }).click(); await p.locator('.record-library tbody tr').first().waitFor();
  await shot('7 database tab');
  await p.context().close(); h.proc.kill(); await new Promise(r => setTimeout(r, 400));
  return out;
}
(async () => {
  const b = await L.browser();
  const a = await shots(b, OLD, 'old'), n = await shots(b, L.APP, 'new');
  // the browser may smooth a corner differently from one run to the next (a few pixels): more than NOISE is a change
  const NOISE = 16, { execFileSync } = require('child_process');
  const diff = (k) => JSON.parse(execFileSync('python3', ['-I', '-c', `import sys, json
from PIL import Image, ImageChops
a, b = (Image.open(f).convert('RGB') for f in sys.argv[1:3])
if a.size != b.size: print(json.dumps({'n': -1, 'box': None})); sys.exit()
d = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v else 0)
print(json.dumps({'n': d.histogram()[255], 'box': d.getbbox()}))`, path.join(W, `old-${k}.png`), path.join(W, `new-${k}.png`)]).toString());
  for (const k of Object.keys(a)) {
    const d = !n[k] ? { n: -1 } : a[k].equals(n[k]) ? { n: 0 } : diff(k);
    L.check(`${k}: the same as ${path.basename(OLD)}`, d.n >= 0 && d.n <= NOISE, d.n ? (d.n < 0 ? 'different size' : `${d.n} pixels differ at ${JSON.stringify(d.box)}`) : '');
  }
  L.log('screenshots in', W);
  await L.done(b);
})();
