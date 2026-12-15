import pathlib
p = pathlib.Path('article_formatter.py')
s = p.read_text(encoding='utf-8')
old = """    faq_list = data.get('faq') or []
    if faq_list:
        faq_html = '<h2>よくある質問（FAQ）</h2>'
        for i, qa in enumerate(faq_list[:3], 1):
            faq_html += f"<h3>Q{i}. {qa.get('q','')}</h3><p>A{i}. {qa.get('a','')}</p>"
        parts.append(faq_html)
"""
new = """    faq_list = data.get('faq') or []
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
"""
assert old in s, 'faq block not found'
s = s.replace(old, new)
# dummy mode must not count as success
q = pathlib.Path('hatena_api.py')
t = q.read_text(encoding='utf-8')
t = t.replace('print("Warning: Hatena credentials not set. Skipping actual post (dummy mode).")\n            return True', 'print("Error: Hatena credentials not set. Refusing dummy post.")\n            return False')
q.write_text(t, encoding='utf-8')
p.write_text(s, encoding='utf-8')
print('faq patch applied')
