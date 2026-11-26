// The helper answers only the application it opens itself (http://127.0.0.1:<port>/):
//  - an HTML file opened in the browser, even with the token, gets nothing and changes nothing
//  - another page (another origin) gets nothing; a name that only points to 127.0.0.1 is refused
//  - the page of the application cannot be put in a frame of another page
//  - V24 opened as a file asks nothing of the helper and says where it opens now
// The stand-in helper has the rules of OikonomikoHelper.ps1 (version 9); these checks are on the application side.
// usage: node tests/security_test.js
const path = require('path'); const fs = require('fs'); const os = require('os'); const http = require('http');
const L = require('./lib');
const W = fs.mkdtempSync(path.join(os.tmpdir(), 'sec-'));
const reqs = (h) => (fs.existsSync(path.join(h.work, 'requests.log')) ? fs.readFileSync(path.join(h.work, 'requests.log'), 'utf8') : '');
const queued = (h) => (fs.existsSync(path.join(h.work, 'queue')) ? fs.readdirSync(path.join(h.work, 'queue')).length : 0);
const ATTACK = `async () => {
  const t = 'tt', u = 'http://127.0.0.1:47321';
  const out = {};
  for (const [k, p, o] of [['status', '/status', { headers: { 'x-token': t } }], ['settings', '/settings', { headers: { 'x-token': t } }],
    ['send', '/queue/add', { method: 'POST', headers: { 'x-token': t, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: 'attack-0001', to: ['x@example.com'], subject: 's', body: 'b', attachments: [], meta: {} }) }],
    ['simple', '/queue/add', { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: '{}' }]]) {
    try { const r = await fetch(u + p, o); out[k] = r.status + ' ' + (await r.text()).slice(0, 60); } catch (e) { out[k] = 'blocked: ' + e.message; }
  }
  return out;
}`;
(async () => {
  const h = await L.helper(path.join(W, 'h'), 47321, { env: { MOCK_TOKEN: 'tt' } });
  const b = await L.browser();
  // 1) the page of the application, from the helper
  const r1 = await fetch(h.url);
  L.check('the application is given at http://127.0.0.1:47321/', r1.status === 200 && /Οικονομικό Report/.test(await r1.text()));
  L.check('… and cannot be put in a frame of another page', r1.headers.get('x-frame-options') === 'DENY' && /frame-ancestors 'none'/.test(r1.headers.get('content-security-policy') || ''));
  const app = await L.openApp(b, h, { token: 'tt' });
  const st = await app.evaluate(async () => (await fetch('/status', { headers: { 'x-token': 'tt' } })).json());
  L.check('the application itself is answered', st.authorized === true && st.version === '9');
  // 2) an HTML file opened in the browser that knows the token
  fs.writeFileSync(path.join(W, 'attachment.html'), '<!DOCTYPE html><title>συνημμένο</title><p>x</p>');
  const ctx = await b.newContext(); const f = await ctx.newPage(); await f.goto('file://' + path.join(W, 'attachment.html'));
  const r2 = await f.evaluate(`(${ATTACK})()`);
  L.log('   file page:', JSON.stringify(r2));
  L.check('an HTML file with the token: refused, nothing read', Object.values(r2).every(v => /^403|^blocked/.test(v)) && !/grafeio@/.test(JSON.stringify(r2)));
  L.check('… and nothing put in the outbox', queued(h) === 0);
  // a plain POST is sent by the browser without asking first: it must be refused by the helper itself
  L.check('… refused by the helper itself, not only hidden by the browser', /POST \/queue\/add 403 origin=null/.test(reqs(h)));
  // 3) a page of another origin (as a web page, or another program's page on this PC)
  const srv = http.createServer((q, s) => { s.setHeader('Content-Type', 'text/html; charset=utf-8'); s.end('<!DOCTYPE html><title>άλλη σελίδα</title><p>x</p>'); }).listen(47399);
  const o = await ctx.newPage(); await o.goto('http://localhost:47399/');
  const r3 = await o.evaluate(`(${ATTACK})()`);
  L.log('   other page:', JSON.stringify(r3));
  L.check('a page of another origin: refused, nothing read or queued', Object.values(r3).every(v => /^403|^blocked/.test(v)) && queued(h) === 0 && /POST \/queue\/add 403 origin=http:\/\/localhost:47399/.test(reqs(h)));
  srv.close();
  // 4) a name of another site that points to 127.0.0.1 (DNS rebinding): refused by its Host
  const r4 = await new Promise((res) => http.get({ host: '127.0.0.1', port: 47321, path: '/status', headers: { Host: 'evil.example:47321', 'x-token': 'tt' } }, (r) => { let d = ''; r.on('data', c => (d += c)); r.on('end', () => res([r.statusCode, d])); }));
  L.check('another name for 127.0.0.1: refused', r4[0] === 403 && !/authorized/.test(r4[1]), String(r4[0]));
  // 5) V24 opened as a file: says where it opens now, asks nothing of the helper
  const before = reqs(h).split('\n').length;
  const fp = await ctx.newPage(); await fp.goto('file://' + L.APP); await fp.locator('.file-mode').waitFor({ timeout: 15000 }); await fp.waitForTimeout(2000);
  const note = await fp.locator('.file-mode').innerText(), href = await fp.locator('.file-mode-go').getAttribute('href');
  L.check('opened as a file: it says to open it from the shortcut, with the link', /ανοίγει πλέον από τον βοηθό/.test(note) && href === 'http://127.0.0.1:47321/');
  L.check('… and asks nothing of the helper', reqs(h).split('\n').length === before, `${reqs(h).split('\n').length - before} requests`);
  await L.done(b);
})();
