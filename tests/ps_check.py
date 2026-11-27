"""Structure of a Windows PowerShell script, without Windows: strings ('…', "…" with `-escapes), here-strings
(@'…'@, @"…"@), comments (# … and <# … #>) and the balance of (), {}, []. It cannot run the script: it catches the
mistakes that would stop PowerShell from reading it at all (an unclosed string or bracket), with the line.
usage: python3 -I tests/ps_check.py helper/*.ps1
"""
import sys


def check(path):
    s = open(path, encoding='utf-8-sig').read().replace('\r\n', '\n')
    i, n, line, stack = 0, len(s), 1, []
    pairs = {')': '(', '}': '{', ']': '['}
    while i < n:
        c = s[i]
        if c == '\n':
            line += 1; i += 1; continue
        if s.startswith('<#', i):
            j = s.find('#>', i + 2)
            if j < 0: return f'{path}:{line}: block comment not closed'
            line += s.count('\n', i, j); i = j + 2; continue
        if c == '#':
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if s.startswith("@'\n", i) or s.startswith('@"\n', i):
            q = s[i + 1]; j = s.find('\n' + q + '@', i + 2)
            if j < 0: return f'{path}:{line}: here-string not closed'
            line += s.count('\n', i, j + 1); i = j + 3; continue
        if c == "'":
            j = i + 1
            while True:
                j = s.find("'", j)
                if j < 0: return f'{path}:{line}: string not closed'
                if s.startswith("''", j): j += 2; continue
                break
            line += s.count('\n', i, j); i = j + 1; continue
        if c == '"':
            j, depth = i + 1, 0
            while j < n:
                if s[j] == '`': j += 2; continue
                if s.startswith('$(', j): depth += 1; j += 2; continue
                if s[j] == ')' and depth: depth -= 1; j += 1; continue
                if s[j] == '"' and not depth:
                    if s.startswith('""', j): j += 2; continue
                    break
                j += 1
            if j >= n: return f'{path}:{line}: string not closed'
            line += s.count('\n', i, j); i = j + 1; continue
        if c in '({[':
            stack.append((c, line))
        elif c in ')}]':
            if not stack or stack[-1][0] != pairs[c]:
                return f'{path}:{line}: «{c}» without its opening' + (f' (open «{stack[-1][0]}» of line {stack[-1][1]})' if stack else '')
            stack.pop()
        i += 1
    if stack:
        return f'{path}:{stack[-1][1]}: «{stack[-1][0]}» not closed'
    return None


bad = [e for e in (check(p) for p in sys.argv[1:]) if e]
for e in bad:
    print(e)
for p in sys.argv[1:]:
    print('ok' if not any(e.startswith(p + ':') for e in bad) else 'BAD', p)
sys.exit(1 if bad else 0)
