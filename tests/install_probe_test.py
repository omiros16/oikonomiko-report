"""The request «Εγκατάσταση.cmd» sends to find the version of the running helper (install.ps1, Helper-Version) must
be answered by the helper 9 with its version. The request is taken from install.ps1 as it is, sent over plain TCP
to the stand-in helper (same Host / Origin rules as the helper), and read with the same pattern as install.ps1.
usage: python3 -I tests/install_probe_test.py [install.ps1]
"""
import glob, os, re, socket, subprocess, sys, tempfile, time

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ps1 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, 'helper', 'install.ps1')
s = open(ps1, encoding='utf-8-sig').read()
m = re.search(r'GetBytes\("(GET /status [^"]*)"\)', s)
if not m: sys.exit('FAIL the request of Helper-Version not found in ' + ps1)
req = m.group(1).replace('`r', '\r').replace('`n', '\n').encode('ascii')
pat = re.search(r"-match '(\"version\"[^']*)'", s).group(1)
port = int(re.search(r"Connect\('127\.0\.0\.1', (\d+)\)", s).group(1))
want = re.search(r"if \(\$v -ne '(\d+)'\)", s).group(1)
ver = re.search(r"^\$Version = '(\d+)'", open(os.path.join(root, 'helper', 'OikonomikoHelper.ps1'), encoding='utf-8-sig').read(), re.M).group(1)

app = sorted(glob.glob(os.path.join(root, 'app', 'Oikonomiko_Report V*.html')))[-1]
work = tempfile.mkdtemp(prefix='probe-')
h = subprocess.Popen([sys.executable, '-I', os.path.join(root, 'tests', 'mock_helper.py'), work, str(port), os.path.dirname(app)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, 'MOCK_VERSION': ver})
bad = 0
def check(ok, what, extra=''):
    global bad
    print(('OK  ' if ok else 'FAIL') + ' ' + what + (' · ' + extra if extra else ''))
    bad += not ok
try:
    for _ in range(100):
        try: socket.create_connection(('127.0.0.1', port), 0.2).close(); break
        except OSError: time.sleep(0.1)
    c = socket.create_connection(('127.0.0.1', port), 3)
    c.sendall(req)
    out = b''
    while True:
        b = c.recv(4096)
        if not b: break
        out += b
    c.close()
    t = out.decode('utf-8', 'replace')
    v = re.search(pat.replace('\\s', r'\s').replace('\\d', r'\d'), t)
    check(bool(v), 'the helper answers the request of the installation with its version', t.split('\r\n', 1)[0])
    check(bool(v) and v.group(1) == want == ver, 'the installation expects the version the helper says', f'helper {ver}, install.ps1 {want}, answered {v.group(1) if v else "?"}')
finally:
    h.terminate(); h.wait()
print('\nerrors: ' + ('none' if not bad else str(bad)))
sys.exit(1 if bad else 0)
