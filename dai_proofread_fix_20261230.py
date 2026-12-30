# dai proofread fix 20261230: opening order + FAQ dedupe + image/CTA gate.
# 2026-12-30 proofread defects: generated posts put [PR] first with short
# template titles (fixed in articles); Yahoo drafts had a 2nd generic FAQ,
# trailing repeated headings and only 1 image. Never touch reservation/
# travel/feature flows: install() skips those names.
import re
def _plain(x):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', str(x or ''))).strip()
def _paras(h):
    return re.findall(r'<p[^>]*>.*?</p>', h or '', flags=re.S | re.I)
def fix_opening(html, title=''):
    h = str(html or '')
    paras = _paras(h)
    if not paras or 'PR' not in _plain(paras[0])[:8]:
        return h
    pr = paras[0]
    rest = [p for p in paras[1:] if _plain(p) and not _plain(p).startswith(('結論', '価格'))]
    if len(rest) >= 3:
        h = h.replace(pr, '', 1)
        return h.replace(rest[2], rest[2] + pr, 1)
    t = str(title or '').strip()
    need = t.split('、')[0] if '、' in t else t
    lines = [need + '。', '毎日の使い勝手で選びたい。', '価格と仕様を確かめました。']
    return ''.join('<p>%s</p>' % x for x in lines) + h
def dedupe_faq(html):
    parts = re.split(r'(<h2[^>]*>.*?</h2>)', str(html or ''), flags=re.S | re.I)
    out, seen, skip = [], False, False
    for p in parts:
        if re.match(r'<h2', p or '', flags=re.I):
            head = _plain(p)
            if head.startswith('よくある質問'):
                skip, seen = seen, True
            elif head in ('確認ポイント', 'よくある疑問'):
                skip = True
            else:
                skip = False
        if not skip:
            out.append(p)
    return ''.join(out)
def article_issues(html):
    h = str(html or '')
    iss = []
    paras = _paras(h)
    if paras and 'PR' in _plain(paras[0])[:8]:
        iss.append('opening_pr_before_appeal')
    if len(re.findall('よくある質問', h)) != 1:
        iss.append('faq_section_not_one')
    if len(re.findall(r'Q[123]\.', h)) < 3:
        iss.append('faq_not_three')
    if len(re.findall(r'<img\b', h, flags=re.I)) < 2:
        iss.append('images_less_than_two')
    if 'example.com' in h or 'href="#"' in h:
        iss.append('cta_placeholder_link')
    if not re.search(r'background\s*:\s*#(c0392b|d32f2f|e53935|b71c1c)', h, flags=re.I):
        iss.append('cta_not_red')
    return iss
def install(g):
    if g.get('_dai_proofread_20261230'):
        return
    g['_dai_proofread_20261230'] = True
    for name in ('apply', 'apply_item'):
        fn = g.get(name)
        if not callable(fn) or any(x in name for x in ('reservation', 'travel', 'yoyaku')):
            continue
        def wrap(fn=fn):
            def inner(*a, **k):
                r = fn(*a, **k)
                if isinstance(r, (list, tuple)) and len(r) >= 2 and isinstance(r[1], str):
                    h = dedupe_faq(fix_opening(r[1], r[0] if r else ''))
                    reasons = list(r[2] or []) if len(r) >= 3 else []
                    reasons += [x for x in article_issues(h) if x not in reasons]
                    return (r[0], h, reasons) + tuple(r[3:])
                if isinstance(r, dict):
                    r = dict(r)
                    for kk in ('html', 'content', 'body'):
                        if kk in r and isinstance(r[kk], str):
                            r[kk] = dedupe_faq(fix_opening(r[kk], r.get('title', '')))
                return r
            return inner
        g[name] = wrap()
    g['fix_opening'] = fix_opening
    g['dedupe_faq'] = dedupe_faq
    g['article_issues'] = article_issues
