"""The lock of the shared database is let go even when the SERVER stops answering in the middle of a save.
Before, «/db/unlock» first checked the folder of the SERVER and failed with it: the helper kept the lock up to 60 s
and every save of this PC waited («Περιμένω: άλλος υπολογιστής αποθηκεύει…»). Against the stand-in helper, which
has the same order of checks as the helper (helper/OikonomikoHelper.ps1, Handle-Db).
usage: python3 -I tests/db_unlock_test.py
"""
import json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 47331
work = tempfile.mkdtemp(prefix='unlock-')
server = os.path.join(work, 'server')
os.makedirs(os.path.join(server, 'kb'))  # the stand-in keeps \\SERVER\d2\kb in <server>/kb
h = subprocess.Popen([sys.executable, '-I', os.path.join(root, 'tests', 'mock_helper.py'), work, str(PORT), os.path.join(root, 'app'), server],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     env={**os.environ, 'MOCK_TOKEN': 'tk', 'MOCK_DBROOT': '\\\\SERVER\\d2\\kb'})
bad = 0
def check(ok, what, extra=''):
    global bad
    print(('OK  ' if ok else 'FAIL') + ' ' + what + (' · ' + extra if extra else ''))
    bad += not ok
def api(path, data):
    r = urllib.request.Request(f'http://127.0.0.1:{PORT}{path}', json.dumps(data).encode(), {'Content-Type': 'application/json', 'X-Token': 'tk'})
    try:
        with urllib.request.urlopen(r, timeout=5) as f: return f.status, json.loads(f.read() or b'{}')
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}')
try:
    for _ in range(100):
        try: urllib.request.urlopen(f'http://127.0.0.1:{PORT}/status', timeout=0.3); break
        except Exception: time.sleep(0.1)
    c, r = api('/db/lock', {})
    check(c == 200 and r.get('lockId'), 'a save takes the lock', str(c))
    open(os.path.join(work, 'FAIL_DB'), 'w').close()       # the SERVER stops answering in the middle of the save
    c2, _ = api('/db/tail', {'offset': 0})
    check(c2 == 503, 'the save fails: the SERVER does not answer', str(c2))
    c3, _ = api('/db/unlock', {'lockId': r.get('lockId', '')})
    check(c3 == 200, 'the lock is let go all the same', str(c3))
    os.unlink(os.path.join(work, 'FAIL_DB'))                # the SERVER is back
    c4, r4 = api('/db/lock', {})
    check(c4 == 200, 'the next save takes the lock at once, it does not wait a minute', f'{c4} {r4.get("error", "")}')
    c4 == 200 and api('/db/unlock', {'lockId': r4['lockId']})
finally:
    h.terminate(); h.wait()
print('\nerrors: ' + ('none' if not bad else str(bad)))
sys.exit(1 if bad else 0)
