// Common parts of the tests: the stand-in helper, a browser on the application as the office opens it
// (http://127.0.0.1:<port>/ from the helper), checks. Only made-up clients (tests/fixtures).
const { chromium } = require('playwright'); const path = require('path'); const fs = require('fs'); const { spawn, execFileSync } = require('child_process');
const REPO = path.resolve(__dirname, '..');
const APP = process.env.APP || newestApp();
function newestApp() {
  const l = fs.readdirSync(path.join(REPO, 'app')).filter(n => /^Oikonomiko_Report.*\.html$/.test(n)).sort((a, b) => (+(b.match(/V(\d+)/) || [0, 0])[1]) - (+(a.match(/V(\d+)/) || [0, 0])[1]));
  return path.join(REPO, 'app', l[0]);
}
const FIX = path.join(REPO, 'tests', 'fixtures');
const errs = [];
const log = (...a) => console.log(...a);
const check = (label, ok, extra = '') => { log(`${ok ? 'OK  ' : 'FAIL'} ${label}${extra ? ' · ' + extra : ''}`); if (!ok) errs.push(label); return ok; };
const until = async (fn, ms = 20000, step = 200) => { const t0 = Date.now(); for (;;) { const v = await fn().catch(() => null); if (v) return v; if (Date.now() - t0 > ms) return null; await new Promise(r => setTimeout(r, step)); } };
const sha = (f) => require('crypto').createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const helpers = [];
// a stand-in helper with the application folder of the given HTML; env: MOCK_TOKEN, MOCK_DBROOT, MOCK_VERSION
async function helper(work, port, opts = {}) {
  fs.rmSync(work, { recursive: true, force: true }); fs.mkdirSync(work, { recursive: true });
  const appDir = path.join(work, 'appdir'); fs.mkdirSync(appDir);
  fs.copyFileSync(opts.app || APP, path.join(appDir, path.basename(opts.app || APP)));
  const env = { ...process.env, ...(opts.env || {}) };
  const h = spawn('python3', ['-I', path.join(__dirname, 'mock_helper.py'), work, String(port), appDir, opts.server || path.join(work, 'server')], { stdio: 'ignore', env });
  helpers.push(h);
  await until(async () => (await fetch(`http://127.0.0.1:${port}/status`)).status > 0, 10000, 100);
  return { work, port, url: `http://127.0.0.1:${port}/`, code: () => fs.readFileSync(path.join(work, 'code.txt'), 'utf8').trim(), proc: h };
}
async function browser() { return chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {}); }
// a page of the application; token: set in this browser before (the PC was paired already)
async function openApp(b, h, opts = {}) {
  const ctx = await b.newContext({ acceptDownloads: true, viewport: { width: 1360, height: 950 }, locale: 'el-GR', timezoneId: 'Europe/Athens' });
  const p = await ctx.newPage();
  opts.clock && await p.clock.setFixedTime(new Date(opts.clock));
  p.on('pageerror', e => errs.push(`pageerror (${h.port}): ${e.message}`));
  p.on('dialog', d => (opts.dialogs && opts.dialogs.push(d.message()), d.accept()));
  await p.goto(h.url); await p.waitForSelector('main.simple-app');
  if (opts.token) { await p.evaluate(t => localStorage.setItem('oikonomiko-report-mail-token-v1', t), opts.token); await p.reload(); await p.waitForSelector('main.simple-app'); }
  return p;
}
const upload = async (p, files) => { await p.setInputFiles('input[aria-label="Επιλογή λογιστικού αρχείου"]', files.map(f => path.join(FIX, f))); await p.waitForSelector('.report-editor'); };
async function pdf(p, out) {
  await p.locator('label.confirm button[role=checkbox]').click(); await p.locator('button.generate-button').click(); await p.waitForSelector('#final-report'); await p.waitForTimeout(400);
  const [d] = await Promise.all([p.waitForEvent('download'), p.getByRole('button', { name: 'Λήψη PDF' }).click()]); await d.saveAs(out); return out;
}
const eml = (f, pic) => JSON.parse(execFileSync('python3', ['-I', path.join(__dirname, 'eml_check.py'), f, ...(pic ? [pic] : [])]).toString());
async function done(b) {
  log('\nerrors:', errs.length ? errs : 'none');
  b && await b.close(); helpers.forEach(h => h.kill());
  process.exit(errs.length ? 1 : 0);
}
process.on('unhandledRejection', e => { console.error(e); errs.push('crash: ' + e.message); helpers.forEach(h => h.kill()); process.exit(1); });
module.exports = { REPO, APP, FIX, errs, log, check, until, sha, helper, browser, openApp, upload, pdf, eml, done };
