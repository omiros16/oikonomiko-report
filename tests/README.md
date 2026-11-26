# Tests

Only made-up clients and amounts (`fixtures/`, made by `fixtures/make_fixtures.py`). Never put files of real clients
here.

```
bash tests/run_all.sh
```

| Test | What it checks |
|---|---|
| `ps_check.py` | the helper scripts can be read by PowerShell (strings, here-strings, brackets); it cannot run them |
| `install_probe_test.py` | the request «Εγκατάσταση.cmd» sends to ask the running helper its version (taken from `install.ps1` as it is) gets the version |
| `db_unlock_test.py` | when the SERVER stops answering in the middle of a save, the lock of the shared database is let go all the same (else every next save of the PC waited) |
| `mail_fill_test.js` | the email of a client: templates plain and formatted, pasted Word/Gmail text, pictures inside (cid), no scripts |
| `pdf_test.js` | the report PDF is the same, byte for byte, as in `pdf_hashes.json` (recorded from V23), one page each |
| `security_test.js` | the helper answers only the application it opens (not HTML files, not other pages); V24 as a file only says where it opens |
| `shared_test.js` | two PCs: first connection with the popup code, files and templates shared, an email with the logo, a client email kept when the SERVER stops answering in the middle of its save (and the lock let go), a script put in a template by hand runs nothing |
| `batch_mail_test.js` | «Μαζικές αναφορές» → emails through the queue, each with its own PDF; drafts |

`mock_helper.py` stands in for `helper/OikonomikoHelper.ps1` (version 9) with the same API and rules: the application is
opened from it at `http://127.0.0.1:47321/`, emails are written as `.eml` files, the shared database is a folder.

When the PDF is meant to change (only when the office asks for it), record the new reference after checking the new
PDFs by eye: `node tests/pdf_test.js record "app/Oikonomiko_Report V<n>.html"`.

Needs Node with Playwright and Chromium (`NODE_PATH` to their `node_modules`), Python 3 with `pypdf` or `pdfinfo`.
