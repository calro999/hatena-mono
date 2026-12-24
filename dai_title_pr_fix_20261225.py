# -*- coding: utf-8 -*-
"""dai 2026-12-25 hatena: same title/PR rules as rakuten. Patch gate, fix recent entries."""
import os, re, json, ast, requests, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
NS = {'atom': 'http://www.w3.org/2005/Atom', 'app': 'http://www.w3.org/2007/app'}

def get_patch():
    src = requests.get('https://raw.githubusercontent.com/calro999/rakuten-blog/main/dai_title_pr_fix_20261225.py', timeout=30).text
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'PATCH':
            return ast.literal_eval(node.value)
    raise RuntimeError('PATCH not found')

def patch_gate():
    patch = get_patch()
    p = 'quality_gate_20261217.py'
    s = open(p, encoding='utf-8').read()
    if 'dai 2026-12-25 title/PR rules' not in s:
        open(p, 'w', encoding='utf-8').write(s.rstrip() + '\n' + patch + '\n'); print('PATCHED gate', flush=True)
    if os.path.exists('quality_rules.py'):
        r = open('quality_rules.py', encoding='utf-8').read()
        r2 = r.replace('html[:600]', 'html[:2500]').replace('PR表記が冒頭にない', 'PR表記が冒頭3行の直後にない')
        if r2 != r: open('quality_rules.py', 'w', encoding='utf-8').write(r2); print('PATCHED quality_rules PR range', flush=True)
    import quality_gate_20261217 as q
    print('TITLE_TEST', q._dai_title_bad('布団に入っても足が冷たい夜に、眠る前のひんやりをやわらげたい'), q.fix_title('布団に入っても足が冷たい夜に', {'itemName': '洗える 電気毛布 温度調節'}), flush=True)
    return q

def gemini_titles(q, items):
    key = os.environ.get('GEMINI_API_KEY', '')
    if not key or not items: return {}
    try:
        models = requests.get('https://generativelanguage.googleapis.com/v1beta/models', params={'key': key}, timeout=30).json().get('models', [])
        names = [m['name'] for m in models if 'flash' in m['name'] and 'generateContent' in m.get('supportedGenerationMethods', [])]
        model = sorted(names, key=len)[0] if names else 'models/gemini-2.0-flash'
    except Exception: model = 'models/gemini-2.0-flash'
    result = {}
    for i in range(0, len(items), 8):
        chunk = items[i:i+8]
        lines = [f"{j}. 旧タイトル:{it['title']}\n本文冒頭:{q._dai_plain(it['body'])[:700]}" for j, it in enumerate(chunk)]
        prompt = ('ブログ記事タイトルを各1つ作り、JSON配列の文字列だけ返してください。条件:22〜38字。商品カテゴリ名を必ず入れ、特徴と魅力が分かる独自キャッチにする。毎回切り口を変えクリックしたくなる表現。禁止:【】接頭辞、末尾の季節語(冬/春/夏/秋)、商品名・ブランド・型番・価格・モール名、抽象的すぎる表現、本文にない性能の断定。\n' + '\n\n'.join(lines))
        try:
            r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/{model}:generateContent', params={'key': key}, json={'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': 0.9}}, timeout=90)
            txt = r.json()['candidates'][0]['content']['parts'][0]['text']
            arr = json.loads(re.search(r'\[.*\]', txt, re.S).group(0))
            for j, t in enumerate(arr[:len(chunk)]):
                t = str(t).strip().strip('"')
                if not q._dai_title_bad(t): result[chunk[j]['key']] = t
                else: print('GEMINI rejected', t, q._dai_title_bad(t), flush=True)
        except Exception as e: print('GEMINI err', e, flush=True)
    print('GEMINI ok', len(result), '/', len(items), flush=True)
    return result

def main():
    q = patch_gate()
    user = os.environ.get('HATENA_ID') or 'TM-net'
    blog = os.environ.get('HATENA_BLOG_ID') or 'mono-repo.hatenablog.jp'
    auth = (user, os.environ['HATENA_API_KEY'])
    url = f'https://blog.hatena.ne.jp/{user}/{blog}/atom/entry'
    entries = []
    while url and len(entries) < 120:
        r = requests.get(url, auth=auth, timeout=60); print('FETCH', r.status_code, url, flush=True); r.raise_for_status()
        root = ET.fromstring(r.content)
        for e in root.findall('atom:entry', NS):
            title = e.findtext('atom:title', '', NS)
            body = e.findtext('atom:content', '', NS) or ''
            edit = alt = ''
            for l in e.findall('atom:link', NS):
                if l.get('rel') == 'edit': edit = l.get('href')
                if l.get('rel') == 'alternate': alt = l.get('href')
            cats = [c.get('term') for c in e.findall('atom:category', NS) if c.get('term')]
            summary = e.findtext('atom:summary', '', NS) or ''
            entries.append({'key': edit, 'title': title, 'body': body, 'edit': edit, 'alt': alt, 'cats': cats, 'summary': summary})
        nxt = [l.get('href') for l in root.findall('atom:link', NS) if l.get('rel') == 'next']
        url = nxt[0] if nxt else None
    print('ENTRIES', len(entries), flush=True)
    targets = []
    for e in entries:
        bad = q._dai_title_bad(e['title'])
        plain = q._dai_plain(e['body'])
        pr_top = plain[:20].startswith('【PR】') or plain[:10].startswith('PR')
        if bad or pr_top: targets.append(dict(e, bad=bad, pr_top=pr_top))
    print('TARGETS', len(targets), 'title_bad', sum(bool(t['bad']) for t in targets), 'pr_top', sum(t['pr_top'] for t in targets), flush=True)
    for t in targets: print('TARGET', t['bad'], 'PR' if t['pr_top'] else '', t['title'], t['alt'], flush=True)
    new_titles = gemini_titles(q, [t for t in targets if t['bad']])
    used = set(e['title'] for e in entries)
    fixed = title_fixed = pr_fixed = 0
    for t in targets:
        new_title = t['title']
        if t['bad']:
            new_title = new_titles.get(t['key']) or q.fix_title(t['title'], {'itemName': t['title'] + ' ' + q._dai_plain(t['body'])[:500]})
            if new_title in used: new_title = q._dai_build_title({'itemName': t['title'] + ' ' + q._dai_plain(t['body'])[:500]}, t['key'])
            used.add(new_title)
        new_body = q._dai_move_pr(t['body']) if t['pr_top'] else t['body']
        if new_title == t['title'] and new_body == t['body']: continue
        cats = ''.join(f'<category term="{escape(c)}"/>' for c in t['cats'])
        summary = f'<summary type="text/plain">{escape(t["summary"])}</summary>' if t['summary'] else ''
        xml = f'<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{escape(new_title)}</title><content type="text/html">{escape(new_body)}</content>{summary}{cats}<app:control><app:draft>no</app:draft></app:control></entry>'
        r = requests.put(t['edit'], auth=auth, data=xml.encode('utf-8'), headers={'Content-Type': 'application/atom+xml; charset=utf-8'}, timeout=60)
        print('FIXED', r.status_code, t['title'], '=>', new_title, 'pr', t['pr_top'], t['alt'], flush=True)
        if r.status_code in (200, 201):
            fixed += 1; title_fixed += new_title != t['title']; pr_fixed += new_body != t['body']
    print(f'RESULT hatena entries={len(entries)} targets={len(targets)} fixed={fixed} title_fixed={title_fixed} pr_fixed={pr_fixed}', flush=True)

if __name__ == '__main__': main()
