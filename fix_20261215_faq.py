import pathlib
p = pathlib.Path('article_formatter.py')
s = p.read_text(encoding='utf-8')
old1 = "faq = article_data.get('faq', [])"
new1 = """faq = article_data.get('faq', [])
        _normalized = []
        for _qa in (faq or []):
            if isinstance(_qa, dict):
                _q = str(_qa.get('q') or _qa.get('question') or _qa.get('Q') or '').strip()
                _a = str(_qa.get('a') or _qa.get('answer') or _qa.get('A') or '').strip()
                if len(_q) >= 5 and len(_a) >= 10:
                    _normalized.append({'q': _q, 'a': _a})
        if len(_normalized) < 3:
            raise ValueError(f'FAQ must have 3 non-empty pairs, got {len(_normalized)}')
        faq = _normalized"""
assert old1 in s
s = s.replace(old1, new1, 1)
q = pathlib.Path('hatena_api.py')
t = q.read_text(encoding='utf-8')
if 'Skipping actual post (dummy mode).' in t:
    t = t.replace('Skipping actual post (dummy mode).', 'Refusing dummy post.')
    idx = t.find('Refusing dummy post.')
    t = t[:idx] + t[idx:].replace('return True', 'return False', 1)
    q.write_text(t, encoding='utf-8')
p.write_text(s, encoding='utf-8')
print('faq patch applied')
