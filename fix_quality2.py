import pathlib, re

def rep(path, pairs):
    p=pathlib.Path(path); s=p.read_text(); o=s
    for a,b in pairs:
        if a in s: s=s.replace(a,b); print(path,'ok',a[:50])
        else: print(path,'NOT FOUND',a[:70])
    if s!=o: p.write_text(s)
    return s

# --- article_generator: title policy + quality gate ---
s=rep('article_generator.py',[])
lines=s.splitlines(True)
for i,ln in enumerate(lines):
    if '購入前に知っておきたい実用アイテム' in ln and 'title' in ln.lower():
        lines[i]='    "title": "価格を入れない独自キャッチコピー。悩み・変化・意外性で惹きつけ、商品が想像できること。テンプレ文型・価格・円表記は禁止。毎回文型を変える",\n'
        print('title prompt replaced')
    if '魅力的なタイトル' in ln:
        lines[i]=ln.replace('魅力的なタイトル','価格なし・テンプレなしの独自キャッチコピー（悩み/変化/意外性、煽り禁止、本文で回収）')
s=''.join(lines)
if 'def validate_quality' not in s:
    s += '''

ALLOWED_CATEGORIES = ["生活家電","キッチン用品","収納・整理","掃除・洗濯","美容・健康","ガジェット","睡眠・寝具","ペット用品","旅行用品","子育て用品","暮らしの雑貨"]
BANNED_TITLE = ["購入前に知っておきたい","実用アイテム","スペック・デメリット・価格","のスペックと使い心地"]
def validate_quality(title, html, categories=None):
    errs=[]
    if re.search(r"[0-9,]+\\s*円|￥|¥", title or ""): errs.append("title-price")
    for b in BANNED_TITLE:
        if b in (title or ""): errs.append("title-template:"+b)
    if len(title or "") < 12: errs.append("title-short")
    for href, label in re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>', html or "", re.S):
        lab=re.sub(r"<[^>]+>","",label)
        if "Amazon" in lab and "amazon.co.jp" not in href: errs.append("cta-amazon-mismatch")
        if ("楽天" in lab) and "rakuten" not in href: errs.append("cta-rakuten-mismatch")
        if "Yahoo" in lab and "yahoo" not in href.lower(): errs.append("cta-yahoo-mismatch")
    if categories:
        for c in categories:
            if c not in ALLOWED_CATEGORIES: errs.append("category-not-allowed:"+str(c))
    if "0円" in (html or ""): errs.append("price-0yen")
    return (not errs), errs
'''
pathlib.Path('article_generator.py').write_text(s)
print('done')

# dai title gate all flows 20261227 (comparison etc; reservation/travel excluded)
try:
    import os as _dai_os, sys as _dai_sys
    _dai_sys.path.insert(0, _dai_os.path.dirname(_dai_os.path.abspath(__file__)) or '.')
    _dai_sys.path.insert(0, _dai_os.getcwd())
    import title_seo_20261227 as _dai_ts_all
    _dai_ts_all.install(globals())
except Exception:
    pass
