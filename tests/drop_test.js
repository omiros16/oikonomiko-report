// Drag and drop of 1, 2 or many files anywhere on the page (V28), with the browser's own drag events for files of the
// disk (CDP Input.dispatchDragEvent), as when they are dragged from a Windows folder. Before, only the box took them; a file
// dropped elsewhere was left to Chrome, which opens a PDF in the place of the application.
// Fails on V27: APP="app/Oikonomiko_Report V27.html" node tests/drop_test.js
const path = require('path'); const fs = require('fs'); const os = require('os'); const { execFileSync } = require('child_process');
const L = require('./lib');
const W = fs.mkdtempSync(path.join(os.tmpdir(), 'drop-')), FX = path.join(W, 'fx'), CLOCK = '2026-12-03T10:00:00+02:00';
execFileSync('python3', ['-I', path.join(__dirname, 'fixes_fixtures.py'), FX]);
fs.writeFileSync(path.join(FX, 'pic.png'), Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64'));
const text = (p, sel) => p.locator(sel).first().innerText({ timeout: 500 }).catch(() => '');
const count = (p, sel) => p.locator(sel).count();
const records = (p) => p.evaluate(() => new Promise((r) => { const q = indexedDB.open('oikonomiko-report-local-v1'); q.onsuccess = () => { try { const g = q.result.transaction('records').objectStore('records').count(); g.onsuccess = () => { r(g.result); q.result.close(); }; } catch { r(0); } }; }));
async function open(b, h = null, o = {}) {
  const p = await L.openApp(b, h, { clock: CLOCK, ...o });
  const c = await p.context().newCDPSession(p);
  // what the application did with the event: Chrome replaces the page only when nobody prevented it
  await p.evaluate(() => { window.__d = []; for (const k of ['dragover', 'drop']) window.addEventListener(k, (e) => window.__d.push([k, e.defaultPrevented, e.dataTransfer?.dropEffect])); });
  p.drag = async (files, x, y, types = ['dragEnter', 'dragOver', 'drop'], items = []) => { for (const type of types) await c.send('Input.dispatchDragEvent', { type, x, y, data: { items, files: files.map((f) => path.join(FX, f)), dragOperationsMask: 1 } }); };
  p.left = async () => { const l = await p.evaluate(() => window.__d); return l.filter((e) => !e[1]).length; };
  return p;
}
const mid = async (p, sel) => { const r = await p.locator(sel).first().boundingBox(); return [Math.round(r.x + r.width / 2), Math.round(r.y + r.height / 2)]; };
const saved = (p, rx, ms = 15000) => L.until(async () => rx.test(await text(p, '.save-success')), ms);
const ONE = /ΔΟΚΙΜΗ ΑΛΦΑ ΑΕ · 01\/01\/2026–30\/09\/2026$/, TWO = /ΔΟΚΙΜΗ ΑΛΦΑ ΑΕ · 01\/01\/2026–30\/09\/2026 και 01\/01\/2025–30\/09\/2025/;
const batch = (p) => L.until(async () => /3 αναφορές/.test(await text(p, '.batch-reports h3')), 25000);
const MANY = ['a_2026.html', 'a_2025.html', 'z_2026_11m.html', 'l_dash.html'];

const CASES = {
  async batch_target(b) {
    const p = await open(b);
    await p.getByRole('tab', {name:/Βάση/}).click();
    await p.locator('.batch-tax select').selectOption('auto');
    await p.drag(MANY,5,8);
    await L.until(async()=>await text(p,'.batch-reports h3'),15000);
    L.check('Database drop preserves explicit tax option', await p.locator('.batch-tax select').inputValue()==='auto' && /2 αναφορές/.test(await text(p,'.batch-reports h3')),await text(p,'.batch-reports h3'));
    await p.context().close();
  },
  async small_batch(b) {
    const p = await open(b);
    await p.getByRole('tab',{name:/Βάση/}).click();
    for(const n of [1,2]) {
      await p.locator('.batch-run').scrollIntoViewIfNeeded({timeout:3000});
      await p.drag(MANY.slice(0,n),...await mid(p,'.batch-run'));
      const ok = await L.until(async()=> (await text(p,'.batch-reports h3')).startsWith(n+(n===1?' αρχείο':' αρχεία')+' · 1 αναφορά') && await p.locator('.batch-zip').isVisible(),7000);
      L.check(n+' files dropped onto batch panel use the same flow as file selection',!!ok,await text(p,'.batch-reports h3'));
      if (!ok) break;
    }
    await p.context().close();
  },
  async hundred_pdfs(b) {
    const printer = await b.newPage();
    const files = [];
    for (let i=1;i<=100;i++) {
      const file = 'many/'+String(i).padStart(3,'0');
      const html = fs.readFileSync(path.join(FX,file+'.html'),'utf8').replace('30/09/2026','30/11/2026');
      await printer.setContent(html+'<style>body{font:14px Arial}td{padding:4px 16px}td:first-child{width:330px}</style>');
      await printer.pdf({path:path.join(FX,file+'.pdf'),format:'A4'});
      files.push(file+'.pdf');
    }
    await printer.close();
    const p = await open(b);
    await p.drag(files,680,600);
    const summary = await L.until(async()=>await text(p,'.batch-reports h3'),180000);
    L.check('100 PDF drag with no prior losses', /100 αρχεία · 100 αναφορές/.test(summary) && await records(p)===100 && !(await p.left()), summary || (await text(p,'.batch-reports')).slice(-350));
    if (await p.locator('.batch-zip').isVisible()) {
      const [d] = await Promise.all([p.waitForEvent('download'),p.locator('.batch-zip').click()]);
      const inspect = "import sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); assert z.testzip() is None; assert len(set(z.namelist()))==100; assert all(n.endswith('.pdf') and z.read(n).startswith(b'%PDF-') for n in z.namelist())";
      execFileSync('python3',['-I','-c',inspect,await d.path()]);
      L.check('100 distinct PDFs in ZIP',true);
    } else L.check('ZIP available',false,(await text(p,'.batch-reports')).slice(0,800));
    await p.drag(files.slice(0,3),680,500);
    L.check('Second drop on database tab', !!await L.until(async()=>/3 αρχεία · 3 αναφορές/.test(await text(p,'.batch-reports h3')),30000),await text(p,'.batch-reports h3'));
    await p.context().close();
  },
  async places(b) {
    for (const [where, at] of [['the box', (p) => mid(p, '.uploader')], ['below the box', async () => [680, 800]], ['the top bar', (p) => mid(p, '.topbar')], ['the edge of the window', async () => [5, 940]]]) {
      const p = await open(b); await p.drag(['a_2026.html'], ...(await at(p)));
      L.check(`1 file on ${where}: read and saved`, !!(await saved(p, ONE)), await text(p, '.save-success'));
      await p.waitForTimeout(300); L.check(`1 file on ${where}: once, Chrome does not open it`, (await records(p)) === 1 && !(await p.left()));
      await p.context().close();
    }
  },
  async two_and_many(b) {
    let p = await open(b); await p.drag(['a_2025.html', 'a_2026.html'], 680, 800);
    L.check('2 files below the box: both saved, compared', !!(await saved(p, TWO)) && /σύγκριση με πέρυσι από το a_2025/.test(await text(p, '.upload-description')), await text(p, '.upload-description'));
    // over the report that is open now, scrolled down
    await p.evaluate(() => window.scrollTo(0, 99999)); await p.waitForTimeout(200); await p.drag(['z_2026_11m.html'], 680, 500);
    L.check('1 more over the open report: the new one, from its top', !!(await saved(p, /ΖΗΤΑ/)) && !!(await L.until(async () => (await p.evaluate(() => window.scrollY)) === 0, 3000)), await text(p, '.save-success'));
    await p.context().close();
    p = await open(b); await p.drag(MANY, 680, 800);
    L.check('4 files below the box: «Μαζικές αναφορές»', !!(await batch(p)), await text(p, '.batch-reports h3'));
    L.check('Three actions after drop, tax off', (await p.locator('.batch-tax select').inputValue()) === 'no'
      && await p.locator('.batch-zip').isVisible() && await p.locator('.batch-drafts').isVisible() && await p.locator('.batch-mail').isVisible());
    // the application shows «Βάση δεδομένων» now: the next ones are dropped there
    await p.drag(['e_2026_11m.html'], 5, 8);
    L.check('… then 1 file on «Βάση δεδομένων»: read in «Αναφορά»', !!(await saved(p, /01\/01\/2026–30\/11\/2026/)), await text(p, '.save-success'));
    await p.context().close();
    p = await open(b); await p.getByRole('tab', { name: /Βάση/ }).click(); await p.waitForTimeout(400); await p.drag(MANY, 680, 500);
    L.check('4 files on «Βάση δεδομένων»: «Μαζικές αναφορές»', !!(await batch(p)), await text(p, '.batch-reports h3')); L.check('… Chrome does not open them', !(await p.left()));
    await p.context().close();
  },
  async refused(b) {
    let p = await open(b);
    // while one is read
    await p.evaluate(() => { const f = Blob.prototype.arrayBuffer; File.prototype.arrayBuffer = async function () { await new Promise((r) => setTimeout(r, 2500)); return f.call(this); }; });
    await p.drag(['a_2026.html'], 680, 800); await L.until(async () => (await count(p, '.uploader.busy')) > 0, 3000);
    await p.drag(['z_2026_11m.html'], 680, 800); const ov = await p.evaluate(() => window.__d.filter((e) => e[0] === 'dragover').pop());
    L.check('while a file is read: the second is refused (cursor), Chrome does not open it', ov[1] && ov[2] === 'none' && !(await p.left()) && !(await count(p, '.uploader.dragging')), JSON.stringify(ov));
    L.check('… and the first is saved, alone', !!(await saved(p, ONE)) && (await records(p)) === 1, await text(p, '.save-success'));
    // leaving the window without a drop
    await p.drag(['a_2025.html'], 680, 800, ['dragEnter', 'dragOver']); await p.waitForTimeout(100); const on = await count(p, '.uploader.dragging');
    const leave = (to) => p.evaluate((t) => { document.body.dispatchEvent(new DragEvent('dragleave', { bubbles: !0, relatedTarget: t ? document.querySelector('.topbar') : null })); }, to);
    await leave(true); await p.waitForTimeout(100); const still = await count(p, '.uploader.dragging'); await leave(false); await p.waitForTimeout(100);
    L.check('dragged out again: the box is marked only meanwhile', on === 1 && still === 1 && (await count(p, '.uploader.dragging')) === 0);
    // a dialog
    await p.locator('.db-open').click(); await p.locator('.mail-overlay').waitFor(); await p.drag(['z_2026_11m.html'], 680, 800); await p.waitForTimeout(800);
    L.check('with a window of the application open: refused, Chrome does not open it', (await records(p)) === 1 && !(await p.left()) && (await count(p, '.mail-overlay')) === 1);
    await p.keyboard.press('Escape'); await p.context().close();
    // no file came (an attachment dragged from another program); a link; text in a field
    p = await open(b);
    const fake = (sel, types) => p.evaluate(([s, t]) => { const e = new Event('drop', { bubbles: !0, cancelable: !0 }); Object.defineProperty(e, 'dataTransfer', { value: { types: t, files: [], dropEffect: 'copy' } }); (s ? document.querySelector(s) : document.body).dispatchEvent(e); return e.defaultPrevented; }, [sel, types]);
    L.check('a link is caught', await fake('', ['text/uri-list', 'text/plain'])); L.check('selected text is not ours', !(await fake('', ['text/plain'])));
    L.check('an attachment that brings no file: caught, and it says what to do', (await fake('', ['Files'])) && !!(await L.until(async () => /Δεν ήρθε αρχείο/.test(await text(p, '.notice')), 3000)), await text(p, '.notice'));
    await p.reload(); await p.waitForSelector('main.simple-app'); await p.getByRole('tab', { name: /Βάση/ }).click(); await p.waitForTimeout(300); await fake('', ['Files']);
    L.check('… also from «Βάση δεδομένων»', !!(await L.until(async () => /Δεν ήρθε αρχείο/.test(await text(p, '.notice')), 3000)));
    await p.context().close();
  },
  // the pictures of an email template are dropped in its text, as before
  async template(b) {
    const work = path.join(W, 'pc'); fs.mkdirSync(work, { recursive: true });
    fs.writeFileSync(path.join(work, 'settings.json'), JSON.stringify({ templates: [{ id: 't1', name: 'Πρότυπο', subject: 'Θέμα', body: 'Κείμενο', html: 'Κείμενο <b>έντονα</b>' }] }));
    const h = await L.helper(work, 47491, { env: { MOCK_TOKEN: 't' }, keep: true }), p = await open(b, h, { token: 't' });
    await p.locator('.mail-open').click(); await L.until(async () => (await count(p, '.mail-rich')) > 0, 10000);
    const [x, y] = await mid(p, '.mail-rich'); await p.drag(['pic.png'], x, y);
    L.check('a picture dropped in the text of the template goes in', !!(await L.until(async () => (await count(p, '.mail-rich img')) > 0, 5000)));
    await p.drag(['a_2026.html'], x, y); await p.waitForTimeout(500);
    const l = await p.evaluate(() => window.__d.filter((e) => e[0] === 'drop'));
    L.check('a file dropped there: not opened by Chrome, not read', l.length >= 1 && l.every((e) => e[1]) && (await records(p)) === 0, JSON.stringify(l));
    await p.context().close();
  },
};
(async () => {
  const b = await L.browser(), want = process.argv.slice(2);
  await Promise.all(Object.entries(CASES).filter(([k]) => !want.length || want.includes(k)).map(([k, f]) => f(b).catch((e) => L.check(`${k}: ${e.message.slice(0, 200)}`, false))));
  fs.rmSync(W, { recursive: true, force: true }); await L.done(b);
})();
