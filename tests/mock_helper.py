"""Stand-in for helper/OikonomikoHelper.ps1 (version 9) in the tests: the same HTTP API and the same rules, on Linux.
It gives the application at http://127.0.0.1:<port>/ and answers only that page (Host, Origin, Sec-Fetch-Site, as
the helper). Emails are not sent: each one is written as an .eml file in <work>/outbox (drafts in <work>/drafts).
The shared database folder is <server>/<last part of the path the application gives>, with the same files, lock
and log as on the SERVER.

usage: python3 -I tests/mock_helper.py <work dir> <port> <app dir> [<server dir>]
  <work>/code.txt       the pairing code of the Windows popup
  <work>/FAIL_DB        while it exists, the shared database folder «is not reachable» (503), as a SERVER that is off
  <work>/FAIL_DB_AT_LOCK  the next time a save takes the lock, it becomes FAIL_DB: the SERVER stops answering in the
                        middle of that save
env MOCK_VERSION        the version it says it is (default 9); MOCK_TOKEN a token already paired;
    MOCK_DBROOT         a shared database folder already set (as a PC that used it before)
"""
import base64, email.message, email.policy, fcntl, http.server, json, os, re, secrets, sys, threading, time
from datetime import datetime

WORK, PORT, APPDIR = sys.argv[1], int(sys.argv[2]), sys.argv[3]
SERVER = sys.argv[4] if len(sys.argv) > 4 else os.path.join(WORK, 'server')
VERSION = os.environ.get('MOCK_VERSION', '9')
HOSTS = {f'127.0.0.1:{PORT}', f'localhost:{PORT}'}
ORIGINS = {f'http://127.0.0.1:{PORT}', f'http://localhost:{PORT}'}
os.makedirs(WORK, exist_ok=True)
LOCK = threading.RLock()
SETF = os.path.join(WORK, 'settings.json')
S = {'email': 'grafeio@example.com', 'name': 'Γραφείο', 'password': 'abcdefghijklmnop', 'token': os.environ.get('MOCK_TOKEN', ''),
     'dbRoot': os.environ.get('MOCK_DBROOT', ''), 'templates': [], 'recipients': {}}
if os.path.exists(SETF):
    S.update(json.load(open(SETF, encoding='utf-8')))
P = {'code': '', 'fails': 0}
Q = []  # the outbox queue: {id, kind, status, file, ...}
DBLOCK = {'fd': None, 'id': '', 't': 0.0}
MARKS = []


def save():
    json.dump(S, open(SETF, 'w', encoding='utf-8'), ensure_ascii=False)


def log(m):
    with open(os.path.join(WORK, 'helper.log'), 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M:%S ') + m + '\n')


def fail(code, text, kind='error'):
    return code, {'ok': False, 'code': kind, 'error': text}


# ---------------------------------------------------------------- the application
def app_page():
    best, bv = None, -1
    for n in os.listdir(APPDIR):
        if n.startswith('Oikonomiko_Report') and n.endswith('.html'):
            m = re.search(r'V(\d+)', n)
            v = int(m.group(1)) if m else 0
            if v > bv:
                best, bv = n, v
    if not best:
        return 404, b'<!DOCTYPE html><p>no application</p>'
    return 200, open(os.path.join(APPDIR, best), 'rb').read()


# ---------------------------------------------------------------- shared database
def root_dir():
    return os.path.join(SERVER, re.split(r'[\\/]', S['dbRoot'].rstrip('\\/'))[-1])


def db_path(rel):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,150}(/[A-Za-z0-9][A-Za-z0-9._-]{0,150})?', rel) or '..' in rel:
        return None
    return os.path.join(root_dir(), rel)


def log_path():
    return os.path.join(root_dir(), 'changes.log')


def log_size():
    p = log_path()
    return os.path.getsize(p) if os.path.exists(p) else 0


def release():
    if DBLOCK['fd'] is not None:
        try:
            fcntl.flock(DBLOCK['fd'], fcntl.LOCK_UN)
            os.close(DBLOCK['fd'])
        except OSError:
            pass
    DBLOCK.update(fd=None, id='')


def expire():
    if DBLOCK['fd'] is not None and time.time() - DBLOCK['t'] > 60:
        release()


def append_log(b):
    with open(log_path(), 'ab+') as f:
        f.seek(0, 2)
        if f.tell() > 0:
            f.seek(-1, 2)
            if f.read(1) != b'\n':
                f.write(b'\n')
        f.write(b)
        f.flush()
        return f.tell()


def handle_db(path, data, raw):
    if path == '/db/config':
        root = str(data.get('root', '')).strip().rstrip('\\/')
        if not re.match(r'^(\\\\[^\\/]+\\[^\\/]+|[A-Za-z]:\\[^\\/])', root):
            return fail(400, 'Γράψε ολόκληρη τη διαδρομή του φακέλου, π.χ. \\\\SERVER\\d2\\Οικονομικό Report - κοινή βάση')
        S['dbRoot'] = root
        os.makedirs(root_dir(), exist_ok=True)
        release(); save()
        return 200, {'ok': True, 'root': root, 'lockOk': True, 'pc': 'PC-' + str(PORT)}
    if path == '/db/unlock':  # as the helper: before the check of the SERVER folder
        if DBLOCK['fd'] is not None and str(data.get('lockId', '')) == DBLOCK['id']:
            release()
        return 200, {'ok': True}
    if not S['dbRoot']:
        return fail(400, 'Δεν έχει οριστεί ο φάκελος της κοινής βάσης σε αυτόν τον υπολογιστή.', 'root')
    if os.path.exists(os.path.join(WORK, 'FAIL_DB')) or not os.path.isdir(root_dir()):
        return fail(503, f'Ο φάκελος της κοινής βάσης δεν είναι προσβάσιμος: {S["dbRoot"]}. Έλεγξε ότι ο υπολογιστής βλέπει τον SERVER.', 'root')
    if path == '/db/tail':
        off, p = int(data.get('offset', 0)), log_path()
        if not os.path.exists(p):
            return (200, b'') if off == 0 else fail(409, 'Το changes.log της κοινής βάσης λείπει.', 'reset')
        with open(p, 'rb') as f:
            ln = os.fstat(f.fileno()).st_size
            if off < 0 or off > ln:
                return fail(409, 'Το changes.log της κοινής βάσης άλλαξε.', 'reset')
            f.seek(off)
            return 200, f.read(min(ln - off, 8 * 1024 * 1024))
    if path == '/db/readmany':
        out = b''
        for rel in data.get('paths') or []:
            full = db_path(str(rel))
            if full and os.path.isfile(full):
                b = open(full, 'rb').read()
                out += f'{len(b)}\n'.encode() + b
            else:
                out += b'-1\n'
        return 200, out
    if path == '/db/lock':
        expire()
        if DBLOCK['fd'] is not None:
            return fail(409, 'Αποθήκευση σε εξέλιξη από άλλο παράθυρο αυτού του υπολογιστή.', 'busy')
        fd = os.open(os.path.join(root_dir(), 'db.lock'), os.O_RDWR | os.O_CREAT)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return fail(409, 'Άλλος υπολογιστής αποθηκεύει στην κοινή βάση.', 'busy')
        DBLOCK.update(fd=fd, id=secrets.token_hex(12), t=time.time())
        if os.path.exists(os.path.join(WORK, 'FAIL_DB_AT_LOCK')):
            os.replace(os.path.join(WORK, 'FAIL_DB_AT_LOCK'), os.path.join(WORK, 'FAIL_DB'))
        return 200, {'ok': True, 'lockId': DBLOCK['id'], 'size': log_size()}
    if path == '/db/commit':
        nl = raw.index(b'\n')
        h = json.loads(raw[:nl].decode('utf-8'))
        expire()
        if DBLOCK['fd'] is None or str(h.get('lock', '')) != DBLOCK['id']:
            return fail(409, 'Το κλείδωμα της κοινής βάσης έληξε. Δοκίμασε ξανά.', 'lock')
        DBLOCK['t'] = time.time()
        pos, parts = nl + 1, []
        for f in h.get('files') or []:
            n, full = int(f['n']), db_path(str(f['p']))
            if not full or n < 0 or pos + n > len(raw):
                return fail(400, 'Μη έγκυρο αίτημα.')
            parts.append((full, raw[pos:pos + n]))
            pos += n
        an = int(h.get('append', 0))
        if an < 0 or pos + an != len(raw):
            return fail(400, 'Μη έγκυρο αίτημα.')
        if an > 0:
            ln = log_size()
            exp = int(h.get('expect', 0))
            if ln < exp or (ln > exp and b'\n' in open(log_path(), 'rb').read()[exp:]):
                return fail(409, 'Η κοινή βάση άλλαξε τη στιγμή της αποθήκευσης.', 'stale')
        for full, b in parts:
            os.makedirs(os.path.dirname(full), exist_ok=True)
            tmp = full + '.' + secrets.token_hex(4) + '.tmp'
            open(tmp, 'wb').write(b)
            os.link(tmp, full)  # fails if the file exists, as File.Move of the helper
            os.unlink(tmp)
        size = append_log(raw[pos:pos + an]) if an else log_size()
        return 200, {'ok': True, 'size': size}
    return fail(404, 'Άγνωστο αίτημα.')


# ---------------------------------------------------------------- email: the queue, written as .eml files
def build_eml(d):
    m = email.message.EmailMessage(policy=email.policy.SMTP)
    m['From'] = f'{S["name"]} <{S["email"]}>'
    m['To'] = ', '.join(x for x in d.get('to') or [] if x)
    if d.get('cc'):
        m['Cc'] = ', '.join(x for x in d['cc'] if x)
    m['Subject'] = str(d.get('subject', ''))
    m.set_content(str(d.get('body', '')))
    if d.get('html'):
        m.add_alternative(str(d['html']), subtype='html')
        hp = m.get_payload()[1]
        for im in d.get('images') or []:
            mt, st = str(im.get('type', 'image/png')).split('/', 1)
            hp.add_related(base64.b64decode(im['contentBase64']), maintype=mt, subtype=st, cid='<' + str(im['cid']) + '>')
    for a in d.get('attachments') or []:
        m.add_attachment(base64.b64decode(a['contentBase64']), maintype='application', subtype='pdf', filename=a['name'])
    return bytes(m)


def worker():
    while True:
        time.sleep(0.2)
        with LOCK:
            q = next((x for x in Q if x['status'] == 'queued'), None)
            if q:
                q['status'] = 'sending'
        if not q:
            if MARKS and S['dbRoot'] and os.path.isdir(root_dir()) and not os.path.exists(os.path.join(WORK, 'FAIL_DB')) and os.path.exists(os.path.join(root_dir(), 'oikonomiko-report-db.json')):
                fd = os.open(os.path.join(root_dir(), 'db.lock'), os.O_RDWR | os.O_CREAT)
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    with LOCK:
                        ops = [{'t': 's', 'e': m} for m in MARKS]
                        MARKS.clear()
                    append_log((json.dumps({'v': 1, 'at': datetime.utcnow().isoformat() + 'Z', 'pc': 'PC-' + str(PORT), 'k': 'helper-' + str(PORT), 'ops': ops}, ensure_ascii=False) + '\n').encode())
                    fcntl.flock(fd, fcntl.LOCK_UN)
                except OSError:
                    pass
                finally:
                    os.close(fd)
            continue
        d = json.load(open(q['file'], encoding='utf-8'))
        folder = os.path.join(WORK, 'drafts' if q['kind'] == 'draft' else 'outbox')
        os.makedirs(folder, exist_ok=True)
        n = len(os.listdir(folder)) + 1
        open(os.path.join(folder, f'{n:03d}.eml'), 'wb').write(build_eml(d))
        with LOCK:
            q['status'], q['sentAt'] = 'sent', datetime.now().astimezone().isoformat()
            if q['kind'] != 'draft':
                MARKS.append({'at': q['sentAt'], 'taxId': q['taxId'], 'client': q['client'], 'dates': q['dates'], 'to': q['to'], 'pc': 'PC-' + str(PORT)})
        os.unlink(q['file'])


def handle_queue(path, data, raw):
    if path == '/queue/add':
        i = str(data.get('id', ''))
        if not re.fullmatch(r'[A-Za-z0-9-]{8,64}', i) or not [x for x in data.get('to') or [] if x]:
            return fail(400, 'Μη έγκυρο αίτημα.')
        os.makedirs(os.path.join(WORK, 'queue'), exist_ok=True)
        if not any(x['id'] == i for x in Q):
            f = os.path.join(WORK, 'queue', i + '.json')
            open(f, 'wb').write(raw)
            meta = data.get('meta') or {}
            Q.append({'id': i, 'kind': 'draft' if data.get('kind') == 'draft' else 'send', 'file': f, 'status': 'queued', 'error': '', 'attempts': 0,
                      'client': str(meta.get('client', '')), 'taxId': str(meta.get('taxId', '')), 'dates': str(meta.get('dates', '')),
                      'to': ', '.join(x for x in data.get('to') or [] if x), 'at': datetime.now().isoformat(), 'sentAt': ''})
        return 200, {'ok': True, 'id': i, 'ahead': 0}
    if path in ('/queue/resume', '/queue/clear'):
        if path == '/queue/clear':
            Q[:] = [x for x in Q if x['status'] != 'sent']
        return 200, {'ok': True}
    q = next((x for x in Q if x['id'] == str(data.get('id', ''))), None)
    if not q:
        return fail(404, 'Το email δεν υπάρχει πια στην ουρά.')
    if path == '/queue/cancel':
        Q.remove(q)
        return 200, {'ok': True}
    return fail(404, 'Άγνωστο αίτημα.')


# ---------------------------------------------------------------- requests, with the rules of the helper
def handle(method, path, headers, raw):
    if headers.get('Host', '') not in HOSTS:
        return fail(403, 'Ο βοηθός δέχεται αιτήματα μόνο από την εφαρμογή.', 'origin')
    if method == 'GET' and path in ('/', '/index.html'):
        return app_page()
    if path == '/favicon.ico':
        return fail(404, 'Άγνωστο αίτημα.')
    origin, site = headers.get('Origin', ''), headers.get('Sec-Fetch-Site', '')
    if (origin and origin not in ORIGINS) or (site and site != 'same-origin'):
        return fail(403, 'Ο βοηθός δέχεται αιτήματα μόνο από την εφαρμογή, όπως ανοίγει από τη συντόμευση «Οικονομικό Report» (http://127.0.0.1:47321).', 'origin')
    authed = bool(S['token']) and headers.get('x-token', '') == S['token']
    data = {}
    if raw and 'json' in headers.get('Content-Type', ''):
        try:
            data = json.loads(raw.decode('utf-8'))
        except ValueError:
            return fail(400, 'Μη έγκυρο αίτημα.')
    if path == '/status' and method == 'GET':
        st = {'ok': True, 'version': VERSION, 'configured': bool(S['email'] and S['password']), 'authorized': authed, 'db': True, 'queue': True, 'drafts': True}
        if authed:
            st.update(dbRoot=S['dbRoot'], pc='PC-' + str(PORT))
        return 200, st
    if path == '/pair/start' and method == 'POST':
        P['code'] = f'{secrets.randbelow(1000000):06d}'
        open(os.path.join(WORK, 'code.txt'), 'w').write(P['code'])
        return 200, {'ok': True, 'shown': True}
    if path == '/pair' and method == 'POST':
        if P['code'] and str(data.get('code', '')) == P['code']:
            S['token'] = S['token'] or secrets.token_hex(24)
            P['code'] = ''
            save()
            return 200, {'ok': True, 'token': S['token']}
        return fail(403, 'Λάθος κωδικός σύνδεσης.')
    if not authed:
        return fail(401, 'Η εφαρμογή δεν είναι συνδεδεμένη με τον βοηθό.', 'auth')
    with LOCK:
        if path == '/queue' and method == 'GET':
            return 200, {'ok': True, 'paused': '', 'pausedKind': '', 'wait': 0,
                         'items': [{k: v for k, v in x.items() if k != 'file'} for x in Q]}
        if path.startswith('/queue/'):
            return handle_queue(path, data, raw)
        if path.startswith('/db/'):
            if DBLOCK['fd'] is not None:
                DBLOCK['t'] = time.time()
            return handle_db(path, data, raw)
        if path == '/settings' and method == 'GET':
            return 200, {'ok': True, 'email': S['email'], 'name': S['name'], 'templates': S['templates'], 'recipients': S['recipients'], 'sent': []}
        if path == '/settings' and method == 'POST':
            if 'templates' in data:
                S['templates'] = [{**{k: str(t.get(k, '')) for k in ('id', 'name', 'subject', 'body')}, **({'html': str(t['html'])} if t.get('html') else {})} for t in data['templates'] or [] if t]
            for k, v in (data.get('recipients') or {}).items():
                if v is None:
                    S['recipients'].pop(k, None)
                else:
                    S['recipients'][k] = {'to': str(v.get('to', '')), 'cc': str(v.get('cc', '')), 'templateId': str(v.get('templateId', ''))}
            save()
            return 200, {'ok': True}
    return fail(404, 'Άγνωστο αίτημα.')


class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def go(self):
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n) if n else b''
        try:
            code, res = handle(self.command, self.path.split('?')[0], self.headers, raw)
        except Exception as e:  # as the helper: an error is an answer, the helper goes on
            log(f'error in {self.path}: {e!r}')
            code, res = fail(500, f'Σφάλμα βοηθού: {e}')
        page = self.command == 'GET' and self.path.split('?')[0] in ('/', '/index.html')
        if isinstance(res, bytes):
            body, ctype = res, ('text/html; charset=utf-8' if page else 'application/octet-stream')
        else:
            body, ctype = json.dumps(res, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8'
        with open(os.path.join(WORK, 'requests.log'), 'a') as f:
            f.write(f'{time.strftime("%H:%M:%S")}.{int(time.time() * 1000) % 1000:03d} {self.command} {self.path} {code} origin={self.headers.get("Origin", "")} site={self.headers.get("Sec-Fetch-Site", "")}\n')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('X-Content-Type-Options', 'nosniff')
        if page:
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = do_OPTIONS = go

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    threading.Thread(target=worker, daemon=True).start()
    http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
