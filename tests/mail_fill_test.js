// The email of a client, from the code of the application itself (taken out of the HTML), in a real Chromium page:
// a formatted template is filled with the same lines as the plain one; pasted text keeps its fonts and colour and
// loses scripts; a picture that cannot be copied becomes a grey box of its size; pictures go inside the email (cid);
// a field split by a change of font is reported, never sent half-filled.
// usage: node tests/mail_fill_test.js
const fs = require('fs'); const os = require('os'); const path = require('path');
const L = require('./lib');
const src = fs.readFileSync(L.APP, 'utf8');
const part = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b, i); if (i < 0 || j < 0) throw new Error('marker not found: ' + a); return src.slice(i, j); };
// De() of the bundle (the same normalising of Greek text)
const code = 'function De(e){return String(e??"").normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").replace(/ς/g,"σ").toUpperCase().replace(/\\s+/g," ").trim()}\n'
  + part('var $mDefTpl', 'function $mTok()') + part('function $mKey(k)', "// A client's figures in words");
const WORD = `<html xmlns:o="urn:schemas-microsoft-com:office:office"><head><style>p.MsoNormal {margin:0cm; font-size:11.0pt; font-family:"Calibri",sans-serif;}</style></head><body lang=EL><!--StartFragment--><p class=MsoNormal><span style='font-size:12.0pt;font-family:"Georgia",serif;color:#1F3864'>Με εκτίμηση,<o:p></o:p></span></p><p class=MsoNormal><b>Υπογραφή <span class=SpellE>Δοκιμής</span></b><o:p></o:p></p><p class=MsoNormal><img width=238 height=238 src="file:///C:/Users/x/AppData/Local/Temp/msohtmlclip1/01/clip_image001.jpg"></p><script>parent.__pwn=1</script><p class=MsoNormal onclick="parent.__pwn=2">Τηλ. 2100000000 <img src=x onerror="parent.__pwn=3"></p><!--EndFragment--></body></html>`;
const GMAIL = `<div dir="ltr" class="gmail_signature" style="color: rgb(34, 34, 34); font-family: Arial, Helvetica, sans-serif; font-size: small;"><div dir="ltr"><img width="96" height="96" src="https://127.0.0.1:9/logo.png"><br><div><b><i><font face="arial, sans-serif" color="#000000">Λογιστικό Γραφείο Δοκιμής</font></i></b></div><div><font size="1" face="arial, sans-serif" color="#000000">ΓΝΩΣΤΟΠΟΙΗΣΗ: δοκιμαστικό κείμενο.</font></div></div></div>`;
(async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'fill-')); fs.writeFileSync(path.join(dir, 'blank.html'), '<!DOCTYPE html><html><head><meta charset="utf-8"></head><body></body></html>');
  const b = await L.browser(); const p = await b.newPage();
  p.on('pageerror', e => L.errs.push('pageerror ' + e.message)); p.on('dialog', d => { L.errs.push('dialog ' + d.message()); d.dismiss(); });
  await p.goto('file://' + path.join(dir, 'blank.html')); await p.addScriptTag({ content: code });
  // a 238 × 238 JPEG, made here
  const jpg = await p.evaluate(() => { const c = document.createElement('canvas'); c.width = c.height = 238; const g = c.getContext('2d'); g.fillStyle = '#22303e'; g.fillRect(0, 0, 238, 238); g.fillStyle = '#fac83c'; g.beginPath(); g.arc(119, 119, 80, 0, 7); g.fill(); return c.toDataURL('image/jpeg', 0.9).split(',')[1]; });

  // 1) the same lines as the plain template, for every combination of empty fields, kept as <br> or as <div> lines
  const r1 = await p.evaluate(() => {
    let out = [], body = $mDefTpl.body, keys = ['σύγκριση', 'φόρος', 'προσωρινή'], norm = (t) => t.replace(/\n{3,}/g, '\n\n').trim();
    for (let m = 0; m < 8; m++) {
      let v = { επωνυμία: 'ΔΟΚΙΜΗ ΑΕ', ΑΦΜ: '900000001', περίοδος: '01/01/2026 - 30/09/2026', έως: '30/09/2026', αποτέλεσμα: 'κέρδη 1.000,00 €', σύγκριση: 'Τα έσοδα αυξήθηκαν.\nΔεύτερη γραμμή.', φόρος: 'Φόρος 22%.', προσωρινή: 'Προσωρινή εικόνα.' };
      keys.forEach((k, i) => m & (1 << i) && (v[k] = ''));
      let plain = norm($mFill(body, v)), br = norm($mHtmlText($mFillHtml($mTextHtml(body), v))), dv = norm($mHtmlText($mFillHtml(body.split('\n').map((l) => `<div>${l ? $mEsc(l) : '<br>'}</div>`).join(''), v)));
      out.push({ m, ok: br === plain && dv === plain, br, dv, plain });
    }
    return out;
  });
  r1.forEach(x => L.check(`fill ${x.m.toString(2).padStart(3, '0')}: the same lines as the plain template`, x.ok, x.ok ? '' : JSON.stringify(x).slice(0, 400)));

  // 2) pasted from Word: fonts of its style sheet inline, black/colour kept, no script, the picture a grey box
  const r2 = await p.evaluate(async (raw) => { let r = await $mCleanPaste({ raw, files: [] }); await new Promise(z => setTimeout(z, 300)); return { ...r, pwn: window.__pwn || 0, text: $mHtmlText(r.html) }; }, WORD);
  L.check('Word: Georgia 12pt in its colour, Calibri 11pt', /font-family:\s*Georgia, serif/.test(r2.html) && /font-size:12pt/.test(r2.html) && /color:rgb\(31, 56, 100\)/.test(r2.html) && /Calibri/.test(r2.html) && /font-size:11pt/.test(r2.html));
  L.check('Word: bold kept, spelling marks gone', /<b[ >]/.test(r2.html) && /Υπογραφή Δοκιμής/.test(r2.html) && !/SpellE|o:p|class=/.test(r2.html));
  L.check('Word: no script, no onclick/onerror, nothing ran', !/script|onclick|onerror/i.test(r2.html) && r2.pwn === 0, 'pwn ' + r2.pwn);
  L.check('Word: the pictures that are files of the computer are grey boxes of their size', r2.lost === 2 && /width="238" height="238"/.test(r2.html) && (r2.html.match(/alt="\[εικόνα που δεν αντιγράφηκε\]"/g) || []).length === 2);
  L.check('Word: the text part reads as it should', r2.text === 'Με εκτίμηση,\nΥπογραφή Δοκιμής\nΤηλ. 2100000000', JSON.stringify(r2.text));

  // 3) a Gmail signature: black text stays black, the small print small, the logo a grey box of 96 × 96
  const r3 = await p.evaluate(async (raw) => $mCleanPaste({ raw, files: [] }), GMAIL);
  L.check('Gmail: black text, the small print 10px, the logo a 96 × 96 grey box', /color:rgb\(0, 0, 0\)/.test(r3.html) && /font-size:7\.5pt/.test(r3.html) && /width="96" height="96"/.test(r3.html) && $holes(r3.html) === 1);
  function $holes(h) { return (h.match(/alt="\[εικόνα που δεν αντιγράφηκε\]"/g) || []).length; }

  // 4) a picture in the clipboard alone (copied from a viewer or «Αντιγραφή εικόνας»): the same JPEG, 100 px wide
  const r4 = await p.evaluate(async (b64) => { let f = new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], 'logo.jpg', { type: 'image/jpeg' }); return $mCleanPaste({ raw: '<img src="https://127.0.0.1:9/x.png">', files: [f] }); }, jpg);
  L.check('clipboard picture: the same JPEG, 100 × 100', r4.lost === 0 && /width="100" height="100"/.test(r4.html) && r4.html.includes(jpg.slice(0, 200)));

  // 5) the html of the email: the picture once, inside (cid), the box of the text black Arial
  const r5 = await p.evaluate((b64) => $mCid(`<p>Α</p><img src="data:image/jpeg;base64,${b64}"><img src="data:image/jpeg;base64,${b64}">`), jpg);
  L.check('cid: the same picture once, the html points to it, black text', r5.images.length === 1 && (r5.html.match(/src="cid:img1\.[a-z0-9]+@oikonomiko"/g) || []).length === 2 && r5.images[0].contentBase64 === jpg && /color:#000000/.test(r5.html));

  // 6) only what is allowed stays
  const r6 = await p.evaluate(() => $mSafe(`<div style="color:red;background:url(javascript:alert(1));position:fixed" onmouseover="x()"><a href="javascript:alert(1)">κ</a><a href="https://example.com" target="_blank">ok</a><iframe src="https://e.com"></iframe><img src="https://e.com/a.png"><img src=x onerror=alert(1)></div>`));
  // a template saved by the application is shown cleaned again (V25): cleaning what is clean changes nothing, so it
  // shows exactly as before, grey boxes and pictures included
  const same = await p.evaluate(async ([w, g, b64]) => {
    let f = new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], 'logo.jpg', { type: 'image/jpeg' }), out = [];
    for (let c of [{ raw: w, files: [] }, { raw: g, files: [] }, { raw: '<img src="https://127.0.0.1:9/x.png">', files: [f] }]) { let h = (await $mCleanPaste(c)).html; out.push($mSafe(h) === h); }
    let t = $mSafe('<p style="font-family: Georgia; font-size: 16px; color: rgb(31, 56, 100)">Α&nbsp;&amp;&lt;Β</p><table border="1" cellpadding="4"><tbody><tr><td align="center">1</td></tr></tbody></table><ul><li><a href="mailto:a@example.com">a</a></li></ul>');
    return [...out, $mSafe(t) === t];
  }, [WORD, GMAIL, jpg]);
  L.check('a clean template cleaned again stays the same (Word, Gmail, picture, table/list/link)', same.every(Boolean), JSON.stringify(same));
  L.check('$mSafe: no handlers, no javascript: links, no frame, no picture from the internet', !/on\w+=|javascript|iframe|e\.com\/a\.png|position|url\(/i.test(r6) && /href="https:\/\/example\.com"/.test(r6) && /color:\s*red/.test(r6), r6);

  // 7) a field split by a change of font: reported
  const r7 = await p.evaluate(() => { let h = $mFillHtml('Καλημέρα {επω<b>νυμία</b>} και {ΑΦΜ}', { επωνυμία: 'Α', ΑΦΜ: '1' }); return { h, left: $mLeft($mQuick(h)) }; });
  L.check('a field with a change of font inside: reported, not sent half-filled', r7.left.length === 1 && r7.left[0] === '{επωνυμία}' && /και 1/.test(r7.h));
  await L.done(b);
})();
