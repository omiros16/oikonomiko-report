"""Describe an .eml: the MIME tree, the pictures inside it (cid) and whether one is the same as a given file, the html,
the text and the attachments.  usage: python3 -I tests/eml_check.py <file.eml> [<picture file>]"""
import email, email.policy, json, re, sys
m = email.message_from_bytes(open(sys.argv[1], 'rb').read(), policy=email.policy.default)
want = open(sys.argv[2], 'rb').read() if len(sys.argv) > 2 else None
tree, cids, att, html, text = [], {}, [], '', ''
def walk(p, d=0):
    global html, text
    tree.append('  ' * d + p.get_content_type())
    if p.is_multipart():
        for q in p.iter_parts():
            walk(q, d + 1)
        return
    ct = p.get_content_type()
    if p.get('Content-ID'):
        cids[p['Content-ID'].strip('<>')] = {'type': ct, 'bytes': len(p.get_content()), 'same': want is not None and p.get_content() == want}
    elif p.get_filename():
        att.append({'name': p.get_filename(), 'type': ct, 'bytes': len(p.get_content())})
    elif ct == 'text/html':
        html = p.get_content()
    elif ct == 'text/plain':
        text = p.get_content().replace('\r\n', '\n')
walk(m)
print(json.dumps({'subject': m['Subject'], 'to': m['To'], 'tree': [t.strip() for t in tree], 'refs': re.findall(r'src="cid:([^"]+)"', html),
                  'cids': cids, 'html': html, 'text': text, 'att': att}, ensure_ascii=False))
