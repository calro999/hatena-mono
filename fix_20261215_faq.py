import pathlib, re
p = pathlib.Path('article_formatter.py')
s = p.read_text(encoding='utf-8')
new_block = '''    faq_list = data.get('faq') or []
    normalized = []
    for qa in faq_list:
        if not isinstance(qa, dict):
            continue
        q = str(qa.get('q') or qa.get('question') or qa.get('Q') or '').strip()
        a = str(qa.get('a') or qa.get('answer') or qa.get('A') or '').strip()
        if len(q) >= 5 and len(a) >= 10:
            normalized.append({'q': q, 'a': a})
    if len(normalized) < 3:
        raise ValueError(f'FAQ must have 3 non-empty pairs, got {len(normalized)}')
    faq_html = '<h2>よくある質問（FAQ）</h2>'
    for i, qa in enumerate(normalized[:3], 1):
        faq_html += f"<h3>Q{i}. {qa['q']}</h3><p>A{i}. {qa['a']}</p>"
    parts.append(faq_html)
'''
pattern = re.compile(r"    faq_list = data\.get\('faq'\).*?(?=    summary =)", re.S)
s2, n = pattern.subn(new_block, s, count=1)
assert n == 1, 'faq block not found'
q = pathlib.Path('hatena_api.py')
t = q.read_text(encoding='utf-8')
t = t.replace('Skipping actual post (dummy mode).', 'Refusing dummy post.')
# return True only in dummy branch: replace first occurrence after dummy warning
idx = t.find('Refusing dummy post.')
if idx >= 0:
    t = t[:idx] + t[idx:].replace('return True', 'return False', 1)
q.write_text(t, encoding='utf-8')
p.write_text(s2, encoding='utf-8')
print('faq patch applied')
