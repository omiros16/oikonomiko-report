"""Build «Βοηθός Οικονομικό Report.zip»: PowerShell and text files as UTF-8 with BOM and CRLF (Windows PowerShell 5.1
reads Greek correctly only with the BOM), .cmd files as plain ASCII with CRLF.
usage: python3 -I pack_helper.py <helper dir> <out.zip>
"""
import os, sys, zipfile
src, out = sys.argv[1:3]
top = 'Βοηθός Οικονομικό Report'
cmd_install = '@echo off\r\nrem Oikonomiko Report - helper setup (once per PC)\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"\r\nif errorlevel 1 pause\r\n'
cmd_remove = '@echo off\r\nrem Oikonomiko Report - remove the helper from this PC\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1"\r\nif errorlevel 1 pause\r\n'
def crlf(t): return t.replace('\r\n', '\n').replace('\n', '\r\n')
files = []
for n in ('OikonomikoHelper.ps1', 'install.ps1', 'uninstall.ps1', 'ΟΔΗΓΙΕΣ.txt'):
    t = open(os.path.join(src, n), encoding='utf-8-sig').read()
    files.append((n, b'\xef\xbb\xbf' + crlf(t).encode('utf-8')))
files.append(('Εγκατάσταση.cmd', cmd_install.encode('ascii')))
files.append(('Απεγκατάσταση.cmd', cmd_remove.encode('ascii')))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for n, b in files:
        z.writestr(top + '/' + n, b)
        print(f'{n:24s} {len(b):7d} bytes')
