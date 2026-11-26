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
- `scripts/pack_helper.py`: builds «Βοηθός Οικονομικό Report.zip» from `helper/`.

The earlier build pipeline (edits applied to the original bundle, a mock helper and about 30 Playwright tests) was
lost with a cloud session; it is not in this repository. A new version starts from the latest HTML in `app/`.

## Rules

- **Never commit client data**: no client PDF/Excel/CSV, no `contacts.csv`, no database backups, no
  `email-settings.json`, no screenshots with client names. Test with made-up clients and numbers only.
- **The report PDF must not change** unless the user asks for it. Check it: generate PDFs from the same inputs with
  the old and the new version with a fixed clock (Playwright `page.clock.setFixedTime`) and compare them byte for
  byte. Since V22 the report always fits on one page (automatic «Παρατηρήσεις» are left out first; if it still
  does not fit, the page is drawn slightly smaller); reports that fit are drawn exactly as before.
- A new version gets the next number (V24, …) and an entry in `CHANGELOG.md`; the old HTML can be removed from
  `app/` once the new one is delivered, since git keeps it.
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

- Chromium and Playwright are preinstalled in the cloud container (`require('playwright')`, `chromium.launch()`).
- Pages are opened from `file://`, as in the office. Set `localStorage` with `page.evaluate` and reload; do not use
  `addInitScript` for it.
- For email, test against a stand-in for the helper on 127.0.0.1:47321 that writes `.eml` files, and check the MIME
  structure: multipart/mixed > alternative (text/plain, related(text/html, images by cid)) > PDF attachment.
