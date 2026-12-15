import pathlib
p = pathlib.Path('article_formatter.py')
lines = p.read_text(encoding='utf-8').splitlines(True)
for i, line in enumerate(lines):
    if 'faq' in line.lower():
        print(i+1, repr(line))
idx = None
for i, line in enumerate(lines):
    if "get('faq'" in line or 'get("faq"' in line:
        idx = i
        break
assert idx is not None, 'faq get line not found'
indent = lines[idx][:len(lines[idx]) - len(lines[idx].lstrip())]
block = [
    indent + '_normalized = []\n',
    indent + 'for _qa in (faq or []):\n',
    indent + '    if isinstance(_qa, dict):\n',
    indent + "        _q = str(_qa.get('q') or _qa.get('question') or _qa.get('Q') or '').strip()\n",
    indent + "        _a = str(_qa.get('a') or _qa.get('answer') or _qa.get('A') or '').strip()\n",
    indent + '        if len(_q) >= 5 and len(_a) >= 10:\n',
    indent + "            _normalized.append({'q': _q, 'a': _a})\n",
    indent + 'if len(_normalized) < 3:\n',
    indent + "    raise ValueError('FAQ must have 3 non-empty pairs')\n",
    indent + 'faq = _normalized\n',
]
lines[idx+1:idx+1] = block
p.write_text(''.join(lines), encoding='utf-8')
q = pathlib.Path('hatena_api.py')
t = q.read_text(encoding='utf-8')
if 'Skipping actual post (dummy mode).' in t:
    t = t.replace('Skipping actual post (dummy mode).', 'Refusing dummy post.')
    j = t.find('Refusing dummy post.')
    t = t[:j] + t[j:].replace('return True', 'return False', 1)
    q.write_text(t, encoding='utf-8')
print('faq patch applied')
