# Instructions for changing Οικονομικό Report

The user is an accounting office in Greece. They write in Greek and want answers in Greek, in plain words. The
application is used every day for many clients: **no mistake is acceptable**, so every change is tested before it
is delivered, and the user is told plainly what was not tested.

## What is here

- `app/Oikonomiko_Report V<N>.html`: the whole application in one file (React bundle with pdf.js, pdf-lib, SheetJS).
  It runs from `file://` in Chrome. Most of it is minified; the parts written for this office are readable code
  inside it: the email module (`$m…`, `$MailSend`, `$MailBatch`, `$MailSettings`, `$RichBox`), the contacts
  matching (`$c…`) and the shared database / backup (`$sh…`, `$bk…`).
- `helper/`: the Windows helper (`OikonomikoHelper.ps1`, `install.ps1`, `uninstall.ps1`, `ΟΔΗΓΙΕΣ.txt`). It listens
  on 127.0.0.1:47321, sends email by Gmail SMTP (System.Net.Mail), puts drafts in Gmail by IMAP, and reads/writes
  the shared database folder on the server.
- `scripts/`: `pack_helper.py` builds «Βοηθός Οικονομικό Report.zip» from `helper/`; `v25_patch.py` made V25 from V23,
  `v26_patch.py` V26 from V25, `v27_patch.py` V27 from V26 and `v28_patch.py` V28 from V27 (exact replacements, each found once; new names must not exist yet); `through.js`
  (names used but not declared), `dupdecl.js` (names declared twice: a second function declaration silently replaces
  the first, as `$mQSet` almost did in V25), `unused.js`.
- `tests/`: made-up fixtures, a stand-in for the helper 8 (`mock_helper.py`) and Playwright tests, the application opened
  as a file; `bash tests/run_all.sh` runs them all. See `tests/README.md`.

A new version: a script of exact replacements on the previous HTML, then
`NODE_PATH=/opt/node-tools/node_modules node scripts/through.js OLD NEW` (two empty lists),
`NODE_PATH=/opt/node-tools/node_modules node scripts/dupdecl.js OLD NEW` (an empty list) and `bash tests/run_all.sh`.
V24 (the application opened from the helper, helper 9) was taken back by the office: it is only in the git history.

«Φορολογητέο αποτέλεσμα» (V26, readable code `$tx…`, `$useTax`, `$TaxNote` before `$pvBuild`): the loss of the previous
year is used only when certain (last year's whole-year record: its taxable result from the parsed lines; this year's
line «ΖΗΜΙΕΣ ΠΡΟΗΓΟΥΜΕΝΟΥ ΕΤΟΥΣ», where a dash means «not entered», not 0; the amount typed before, kept in the client
object as `tax: {loss: {year: amount}, start: {year: "from"}, over: {year: [amounts it was typed over]}}`; the start also
allows the comparison with a last year that begins later). Different amounts never pick one, unless one was typed over them. The report model
`rQ(…, {tax: {loss}})` is shared by the screen, the PDF, «Μαζικές αναφορές» and their emails (`$mClientReport`).

A save in the shared database (V27): the browser's own lock (`$shSolo`, Web Locks) is held first, the number of the
helper's lock is kept in localStorage (`$SH_HELD`) and what the save changes in the copy in `meta/pending`, until the
SERVER has it. Whoever gets the browser's lock and finds them left behind (`$shClean`) gives back the lock and undoes them.

Files dropped on the page (V28): one listener for the window (`$useDrop`), not on the box; it also catches what is refused
(a file being read, a window of the application open), because Chrome opens a dropped PDF in the place of the application.
Email templates are merged when they are saved (`$mTplMerge`): several PCs may have «Email» open.

## Rules

- **Never commit client data**: no client PDF/Excel/CSV, no `contacts.csv`, no database backups, no
  `email-settings.json`, no screenshots with client names. Test with made-up clients and numbers only.
- **The report PDF must not change** unless the user asks for it: `tests/pdf_test.js` compares every scenario byte for
  byte with `tests/pdf_hashes.json` (recorded from V23, with a fixed clock). Since V22 the report always fits on one
  page (automatic «Παρατηρήσεις» are left out first; if it still does not fit, the page is drawn slightly smaller);
  reports that fit are drawn exactly as before.
- A new version gets the next number (V29, …) and an entry in `CHANGELOG.md`. V23 stays in `app/` as the reference of
  `tests/ui_same_test.js`, V25 as the reference of `tests/tax_test.js` (the PDF without «Φορολογητέο αποτέλεσμα», the
  database opened by the previous version), V26 for `tests/fixes_test.js` and `scripts/v27_patch.py`, V27 for `tests/drop_test.js` and `scripts/v28_patch.py`; other old versions can be removed once the new one is delivered.
- The shared database is used by several PCs that may run different versions: a new field must be ignored safely
  by the older versions (e.g. a template keeps `body` as plain text next to `html`).

## The helper

- Windows PowerShell 5.1 reads Greek only from **UTF-8 with BOM**; the ZIP must have `.ps1` and `.txt` files with
  BOM and CRLF, `.cmd` files ASCII with CRLF. Always build it with
  `python3 -I scripts/pack_helper.py helper "Βοηθός Οικονομικό Report.zip"`; the files in `helper/` may be kept
  without BOM.
- `$Version` in `OikonomikoHelper.ps1` and the check `if ($v -ne '…')` in `install.ps1` must match. The app reads
  the version from `GET /status`; formatted email templates need version 8 or later.
- There is no Windows here to run it: check PowerShell changes by careful review, tell the user so, and ask them to
  install it on one PC first and keep the previous version's ZIP as a fallback.

## Testing

- Everything here counts as risky work: check as much as you need to. The comparisons with older versions below (PDF,
  screens, database) are required, even where the user's general rules say not to compare old and new.
- While working, run only the test for the part you changed. Run `bash tests/run_all.sh` once at the end, and again only
  if something changed after it.
- Chromium and Playwright are preinstalled in the cloud container (`require('playwright')`, `chromium.launch()`).
- Pages are opened from `file://`, as in the office (`tests/lib.js`). Set `localStorage` with `page.evaluate` and
  reload; do not use `addInitScript` for it. The bundle is one closure: its functions cannot be called from a test
  page, drive the screen instead.
- For email, check the MIME structure of the `.eml` files of the stand-in (`tests/eml_check.py`): multipart/mixed >
  alternative (text/plain, related(text/html, images by cid)) > PDF attachment.
- When the office asks that nothing on the screen changes, `tests/ui_same_test.js` must pass against the old version.
- A test must fail when the thing it guards breaks: try it once on a build without the fix.
