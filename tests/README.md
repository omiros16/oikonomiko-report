# Tests

Only made-up clients and amounts (`fixtures/`, made by `fixtures/make_fixtures.py`). Never put files of real clients
here.

```
bash tests/run_all.sh
```

| Test | What it checks |
|---|---|
| `ps_check.py` | the helper scripts can be read by PowerShell (strings, here-strings, brackets); it cannot run them |
| `mail_fill_test.js` | the email of a client: templates plain and formatted, pasted Word/Gmail text, pictures inside (cid), no scripts; a clean template cleaned again stays the same |
| `pdf_test.js` | the report PDF is the same, byte for byte, as in `pdf_hashes.json` (recorded from V23), one page each |
| `template_clean_test.js` | a template with a script put in by hand: shown in «Email», nothing runs, the text stays |
| `shared_test.js` | two PCs on the shared database: connection, files and templates shared, an email with the logo; a client email typed while the SERVER does not answer is written later (window open, or opened again); with two windows the email typed last wins; a script put in a template by hand runs nothing |
| `batch_mail_test.js` | «Μαζικές αναφορές» → emails through the queue, each with its own PDF; drafts |
| `tax_test.js` | «Φορολογητέο αποτέλεσμα»: the loss from last year's whole year in the database, from this year's file, typed (kept, found with «Άνοιγμα»), different amounts stop, a business started in the year (one confirmation); the PDF; without it the PDF of V25 byte for byte; V25 opens the same database; «Μαζικές αναφορές» and their email |
| `tax_shared_test.js` | two PCs on the shared database: the loss typed and the start confirmed on A are found on B |
| `fixes_test.js` | one case for every bug of V26 that V27 fixes and of V27 that V28 fixes (`v28_…`); `fixes_fixtures.py` makes its files; every case fails on the version before |
| `drop_test.js` | 1, 2 or many files dropped anywhere on the page, with the browser's own drag events; what is refused; pictures dropped in a template; fails on V27 |
| `ui_same_test.js` | the screens are the same as V23, pixel for pixel (a few pixels of corner smoothing allowed). Not in `run_all.sh` since V26 changes the report screen: run it for a version that must not change the screens |

`mock_helper.py` stands in for `helper/OikonomikoHelper.ps1` (version 8) with the same API and rules: the application is
opened as a file and calls it at `http://127.0.0.1:47321` (a second PC's browser is sent to another port), emails are
written as `.eml` files, the shared database is a folder.

When the PDF is meant to change (only when the office asks for it), record the new reference after checking the new
PDFs by eye: `node tests/pdf_test.js record "app/Oikonomiko_Report V<n>.html"`.

Needs Node with Playwright and Chromium (`NODE_PATH` to their `node_modules`), Python 3 with `pypdf` or `pdfinfo`.
