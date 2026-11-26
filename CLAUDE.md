# Instructions for changing Οικονομικό Report

The user is an accounting office in Greece. They write in Greek and want answers in Greek, in plain words. The
application is used every day for many clients: **no mistake is acceptable**, so every change is tested before it
is delivered, and the user is told plainly what was not tested.

## What is here

- `app/Oikonomiko_Report V<N>.html`: the whole application in one file (React bundle with pdf.js, pdf-lib, SheetJS).
  Since V24 it is opened from the helper at `http://127.0.0.1:47321/`, never as a file (as a file it only shows where
  it opens now). Most of it is minified; the parts written for this office are readable code inside it: the email
  module (`$m…`, `$MailSend`, `$MailBatch`, `$MailSettings`, `$RichBox`), the contacts matching (`$c…`) and the shared
  database / backup (`$sh…`, `$bk…`). Older versions are in the git history.
- `helper/`: the Windows helper (`OikonomikoHelper.ps1`, `install.ps1`, `uninstall.ps1`, `ΟΔΗΓΙΕΣ.txt`). It listens
  on 127.0.0.1:47321, gives the application (the newest `Oikonomiko_Report V<n>.html` of the folder where
  `install.ps1` ran, recorded in `app-folder.txt`), sends email by Gmail SMTP (System.Net.Mail), puts drafts in Gmail
  by IMAP, and reads/writes the shared database folder on the server.
- `scripts/`: `pack_helper.py` (the distribution ZIP: one folder «Οικονομικό Report» with the app and the helper),
  `v24_patch.py` (how V24 was made from V23: exact replacements, each found once), `unused.js` and `through.js`
  (never-read variables of a function; names used but no longer declared after removing code).
- `tests/`: made-up fixtures, a stand-in helper (`mock_helper.py`, same API and rules as the helper 9) and
  Playwright tests; `bash tests/run_all.sh` runs them all. See `tests/README.md`.

A new version is made like V24: a script of exact replacements on the previous HTML (fail if a text is not found
exactly once), then `node scripts/through.js OLD NEW` (must print two empty lists) and `bash tests/run_all.sh`.

## Rules

- **Never commit client data**: no client PDF/Excel/CSV, no `contacts.csv`, no database backups, no
  `email-settings.json`, no screenshots with client names. Test with made-up clients and numbers only.
- **The report PDF must not change** unless the user asks for it: `tests/pdf_test.js` compares every scenario byte
  for byte with `tests/pdf_hashes.json` (recorded from V23, with a fixed clock). Since V22 the report always fits on
  one page (automatic «Παρατηρήσεις» are left out first; if it still does not fit, the page is drawn slightly
  smaller); reports that fit are drawn exactly as before.
- The helper answers only the application it serves (Host, Origin, Sec-Fetch-Site): never accept `Origin: null`
  (files opened in the browser share one storage, so any of them could read the token) and never add CORS headers.
- A new version gets the next number (V25, …) and an entry in `CHANGELOG.md`; the old HTML is removed from `app/`
  once the new one is delivered, since git keeps it.
- The shared database is used by several PCs that may run different versions: a new field must be ignored safely
  by the older versions (e.g. a template keeps `body` as plain text next to `html`).

## The helper

- Windows PowerShell 5.1 reads Greek only from **UTF-8 with BOM**; the ZIP must have `.ps1` and `.txt` files with
  BOM and CRLF, `.cmd` files ASCII with CRLF. Always build it with
  `python3 -I scripts/pack_helper.py helper "app/Oikonomiko_Report V<N>.html" "Οικονομικό Report V<N>.zip"`;
  the files in `helper/` are kept without BOM, with LF.
- `$Version` in `OikonomikoHelper.ps1` and the check `if ($v -ne '…')` in `install.ps1` must match. The app reads
  the version from `GET /status`.
- There is no Windows here to run it: `python3 -I tests/ps_check.py helper/*.ps1` checks that PowerShell can read
  it; the rest is careful review. Tell the user so, ask them to install it on one PC first and keep the previous
  ZIP as a fallback. Mirror every rule of the helper in `tests/mock_helper.py`.
- Not only the browser talks to the helper: `install.ps1` asks the running helper its version over plain TCP
  (`Helper-Version`). A new rule of the helper must be checked against that request too
  (`tests/install_probe_test.py`); V24 was first delivered with a Host header the new rule refused.

## Testing

- Chromium and Playwright are preinstalled in the cloud container (`NODE_PATH=/opt/node22/lib/node_modules`); the
  JavaScript parser for `scripts/unused.js` and `through.js` is in `/opt/node-tools/node_modules`.
- The application is opened from the stand-in helper (`tests/lib.js`: `helper()`, `openApp()`), as in the office.
  Set `localStorage` with `page.evaluate` and reload; do not use `addInitScript` for it.
- For email, check the MIME structure of the `.eml` files (`tests/eml_check.py`): multipart/mixed > alternative
  (text/plain, related(text/html, images by cid)) > PDF attachment.
- A test must fail when the thing it guards breaks: try it once on a build without the fix.
