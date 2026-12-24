# -*- coding: utf-8 -*-
"""dai 2026-12-25 hatena v5 title/PR fix"""
import os, re, json, requests, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
NS = {'atom': 'http://www.w3.org/2005/Atom', 'app': 'http://www.w3.org/2007/app'}
OVERRIDE = '''
_DAI_NOUN += 'エフェクター ワウペダル 体組成計 給餌器 スーツケース 食洗機 ドライブレコーダー シェーバー プロジェクター スマートロック 除雪機 ラベルライター ホットサンドメーカー リンサークリーナー 見守りカメラ 高圧洗浄機 電熱ベスト モニターアーム シーリングライト スマートスピーカー ゲームコントローラー 電動ドライバー 真空パック機 餅つき機 ホームベーカリー 電気ポット 毛玉取り器 宅配ボックス 空気入れ 衣類乾燥機 ペット用バリカン 電動爪切り 歯間ブラシ シャワートイレ 温水洗浄便座 浴室乾燥機 床暖房 電気敷毛布 掛け敷き毛布 冷感敷きパッド 抱き枕 着圧ソックス 足裏マッサージ器 ハンドマッサージャー アイマスク ネックピロー トラベルポーチ 圧縮バッグ パッキングキューブ 変換プラグ 携帯浄水器 防災リュック 非常食 保存水 懐中電灯 モバイル扇風機 ハンディファン ネッククーラー クールリング 汗取りパッド 制汗スプレー 日焼け止めスプレー 虫よけスプレー 蚊取り器 電撃殺虫器'.split()
_dai_prev_bad = _dai_title_bad
def _dai_title_bad(t):
    b = _dai_prev_bad(t)
    if any(x in str(t) for x in ('暮らしの道具','使いやすさにこだわった','毎日の使い心地がぐっと変わる理由','使って実感する便利さとは','暮らしが整う','面倒が減る！','毎日の負担を軽くする','ここで差がつく')): b.append('generic_template')
    return b
'''

def patch_gate():
    patch = requests.get('https://raw.githubusercontent.com/calro999/rakuten-blog/main/dai_patch_snippet_20261225.py', timeout=30).text
    p = 'quality_gate_20261217.py'
    s = open(p, encoding='utf-8').read().split('# === dai 2026-12-25 title/PR rules')[0].rstrip() + '\n'
    open(p, 'w', encoding='utf-8').write(s + patch + OVERRIDE + '\n'); print('PATCHED gate', flush=True)
    if os.path.exists('quality_rules.py'):
        r = open('quality_rules.py', encoding='utf-8').read()
        r2 = r.replace('html[:600]', 'html[:2500]').replace('PR表記が冒頭にない', 'PR表記が冒頭3行の直後にない')
        if r2 != r: open('quality_rules.py', 'w', encoding='utf-8').write(r2)
    import quality_gate_20261217 as q
    return q

def gemini_titles(q, items):
    key = os.environ.get('GEMINI_API_KEY', '')
    if not key or not items: return {}
    result = {}
    for i in range(0, len(items), 8):
        chunk = items[i:i+8]
        lines = [f"{j}. 旧タイトル:{it['title']}\n本文冒頭:{q._dai_plain(it['body'])[:700]}" for j, it in enumerate(chunk)]
        prompt = ('ブログ記事タイトルを各1つ作り、JSON配列の文字列だけ返してください。条件:22〜38字。商品カテゴリ名を必ず入れ、本文から分かる特徴と魅力が伝わる独自キャッチにする。毎回切り口を変えクリックしたくなる表現。禁止:【】接頭辞、末尾の季節語(冬/春/夏/秋)、商品名・ブランド・型番・価格・モール名、抽象的すぎる表現、定型句(暮らしが整う/面倒が減る/使いやすさにこだわった等)、本文にない性能の断定。\n' + '\n\n'.join(lines))
        for model in ('models/gemini-2.5-flash', 'models/gemini-2.0-flash-001', 'models/gemini-2.0-flash'):
            try:
                r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/{model}:generateContent', params={'key': key}, json={'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': 0.9}}, timeout=90)
                if r.status_code != 200:
                    print('GEMINI http', model, r.status_code, r.text[:300], flush=True); continue
                txt = r.json()['candidates'][0]['content']['parts'][0]['text']
                arr = json.loads(re.search(r'\[.*\]', txt, re.S).group(0))
                for j, t in enumerate(arr[:len(chunk)]):
                    t = str(t).strip().strip('"')
                    if not q._dai_title_bad(t): result[chunk[j]['key']] = t
                    else: print('GEMINI rejected', t, q._dai_title_bad(t), flush=True)
                break
            except Exception as e: print('GEMINI err', model, e, flush=True)
    print('GEMINI ok', len(result), '/', len(items), flush=True)
    return result

def main():
    q = patch_gate()
    user = os.environ.get('HATENA_ID') or 'TM-net'
    blog = os.environ.get('HATENA_BLOG_ID') or 'mono-repo.hatenablog.jp'
    auth = (user, os.environ['HATENA_API_KEY'])
    url = f'https://blog.hatena.ne.jp/{user}/{blog}/atom/entry'; entries = []
    while url and len(entries) < 120:
        r = requests.get(url, auth=auth, timeout=60); print('FETCH', r.status_code, flush=True); r.raise_for_status()
        root = ET.fromstring(r.content)
        for e in root.findall('atom:entry', NS):
            edit = alt = ''
            for l in e.findall('atom:link', NS):
                if l.get('rel') == 'edit': edit = l.get('href')
                if l.get('rel') == 'alternate': alt = l.get('href')
            entries.append({'key': edit, 'title': e.findtext('atom:title', '', NS), 'body': e.findtext('atom:content', '', NS) or '', 'edit': edit, 'alt': alt, 'cats': [c.get('term') for c in e.findall('atom:category', NS) if c.get('term')], 'summary': e.findtext('atom:summary', '', NS) or ''})
        nxt = [l.get('href') for l in root.findall('atom:link', NS) if l.get('rel') == 'next']
        url = nxt[0] if nxt else None
    print('ENTRIES', len(entries), flush=True); targets = []
    for e in entries:
        bad = q._dai_title_bad(e['title']); plain = q._dai_plain(e['body'])
        pr_top = plain[:20].startswith('【PR】') or plain[:10].startswith('PR')
        if bad or pr_top: targets.append(dict(e, bad=bad, pr_top=pr_top))
    print('TARGETS', len(targets), 'title_bad', sum(bool(t['bad']) for t in targets), 'pr_top', sum(t['pr_top'] for t in targets), flush=True)
    for t in targets: print('TARGET', t['bad'], 'PR' if t['pr_top'] else '', t['title'], flush=True)
    new_titles = gemini_titles(q, [t for t in targets if t['bad']])
    used = set(e['title'] for e in entries); fixed = title_fixed = pr_fixed = 0
    for t in targets:
        new_title = t['title']
        if t['bad']:
            new_title = new_titles.get(t['key']) or q.fix_title(t['title'], {'itemName': t['title'] + ' ' + q._dai_plain(t['body'])[:300]})
            if new_title in used: new_title = q._dai_build_title({'itemName': t['title'] + ' ' + q._dai_plain(t['body'])[:300]}, t['key'])
            used.add(new_title)
        new_body = q._dai_move_pr(t['body']) if t['pr_top'] else t['body']
        if new_title == t['title'] and new_body == t['body']: continue
        cats = ''.join(f'<category term="{escape(c)}"/>' for c in t['cats'])
        summary = f'<summary type="text/plain">{escape(t["summary"])}</summary>' if t['summary'] else ''
        xml = f'<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{escape(new_title)}</title><content type="text/html">{escape(new_body)}</content>{summary}{cats}<app:control><app:draft>no</app:draft></app:control></entry>'
        r = requests.put(t['edit'], auth=auth, data=xml.encode('utf-8'), headers={'Content-Type': 'application/atom+xml; charset=utf-8'}, timeout=60)
        print('FIXED', r.status_code, t['title'], '=>', new_title, 'pr', t['pr_top'], flush=True)
        if r.status_code in (200, 201): fixed += 1; title_fixed += new_title != t['title']; pr_fixed += new_body != t['body']
    print(f'RESULT hatena entries={len(entries)} targets={len(targets)} fixed={fixed} title_fixed={title_fixed} pr_fixed={pr_fixed}', flush=True)

if __name__ == '__main__': main()
