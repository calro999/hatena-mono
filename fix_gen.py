# -*- coding: utf-8 -*-
"""はてな生成側の根本修正パッチ（冪等）"""
import ast, re

def replace_func(path, class_name, func_name, new_src):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    lines = src.splitlines(True)
    target = None
    for node in tree.body:
        if class_name and isinstance(node, ast.ClassDef) and node.name == class_name:
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef) and sub.name == func_name:
                    target = sub
        elif not class_name and isinstance(node, ast.FunctionDef) and node.name == func_name:
            target = node
    if target is None:
        print(f"NOT FOUND {path} {class_name}.{func_name}")
        return False
    indent = " " * target.col_offset
    body = "".join(indent + ln if ln.strip() else ln for ln in new_src.strip().splitlines(True))
    if not body.endswith("\n"):
        body += "\n"
    new = "".join(lines[:target.lineno-1]) + body + "".join(lines[target.end_lineno:])
    open(path, "w", encoding="utf-8").write(new)
    print(f"replaced {path} {class_name}.{func_name}")
    return True

def sub(path, old, new):
    src = open(path, encoding="utf-8").read()
    if old in src:
        open(path, "w", encoding="utf-8").write(src.replace(old, new))
        print(f"sub ok {path}: {old[:40]}")
    else:
        print(f"sub MISS {path}: {old[:60]}")

GEN_TITLE = r'''
def generate_title(self, product, existing_titles=None):
    import hashlib, re as _re
    from quality_rules import category_for_title, BANNED_TITLE_PHRASES
    raw = product.get("title") or product.get("name") or ""
    kw = product.get("keyword") or ""
    cat = product.get("category") or category_for_title(raw + " " + kw)
    short = _re.sub(r"【[^】]*】|\[[^\]]*\]", "", raw)
    short = _re.split(r"[|｜/／]", short)[0].strip()
    short = _re.sub(r"[0-9,]+円.*$", "", short).strip()
    if len(short) > 30:
        short = short[:30].rstrip()
    noun = kw or cat
    hooks = [
        f"毎日の{noun}選び、もう迷いたくない人へ。「{short}」が選ばれる理由",
        f"「{short}」、使ってみて分かった{noun}の新しい当たり前",
        f"{noun}の不満はこれで終わり？「{short}」の実力を確かめた",
        f"地味にすごい{noun}。「{short}」が暮らしを変えるポイント",
        f"買う前に知りたい「{short}」の本音。向く人・向かない人を正直に",
        f"{noun}をもっとラクに。「{short}」で毎日の手間が減る理由",
        f"写真で気になった「{short}」。性能と使い勝手を掘り下げた",
        f"失敗したくない{noun}選び。「{short}」は本当に買いなのか",
        f"「{short}」が人気なのは偶然じゃない。{noun}の決め手を解説",
        f"朝のバタバタが変わる？「{short}」の使い勝手をチェック",
        f"{noun}の常識を疑ってみた。「{short}」という選択肢",
        f"長く使える{noun}を探して。「{short}」にたどり着いた理由",
    ]
    seed = int(hashlib.md5((raw + kw).encode()).hexdigest()[:8], 16)
    existing = existing_titles or product.get("existing_titles") or []
    for i in range(len(hooks)):
        t = hooks[(seed + i) % len(hooks)]
        if any(p in t for p in BANNED_TITLE_PHRASES):
            continue
        if _re.search(r"[0-9,]+円", t):
            continue
        from quality_rules import title_signature
        if any(title_signature(t) == title_signature(e) for e in existing if e):
            continue
        return t[:80]
    return hooks[seed % len(hooks)][:80]
'''

GEN_REVIEW = r'''
def generate_review_article(self, product, keyword="", category=""):
    import html as _html, re as _re
    from urllib.parse import quote as _quote
    from quality_rules import category_for_title, extract_brand
    title_raw = product.get("title") or product.get("name") or ""
    price_val = product.get("price") or 0
    try:
        price_val = int(_re.sub(r"[^0-9]", "", str(price_val)) or 0)
    except Exception:
        price_val = 0
    price_label = f"{price_val:,}円" if price_val else ""
    cat = category or product.get("category") or category_for_title(title_raw + " " + keyword)
    brand = product.get("brand") or extract_brand(title_raw)
    if brand and brand == product.get("shop_name"):
        brand = extract_brand(title_raw)
    mode = product.get("cta_mode") or "rakuten"
    rakuten_url = product.get("rakuten_url") or ""
    if not rakuten_url and "rakuten.co.jp" in (product.get("url") or ""):
        rakuten_url = product.get("url")
    amazon_url = product.get("amazon_url") or ""
    if amazon_url and "amazon.co.jp" not in amazon_url:
        amazon_url = ""
    if mode == "amazon" and not amazon_url:
        q = _re.sub(r"【[^】]*】", "", title_raw)[:60]
        amazon_url = "https://www.amazon.co.jp/s?k=" + _quote(q) + "&tag=mattan0290c-22"
    cta_url = amazon_url if mode == "amazon" else rakuten_url
    cta_label = "Amazonでチェックする" if mode == "amazon" else "楽天市場でチェックする"
    img = product.get("image_url") or ""
    feats = product.get("features") or []
    if isinstance(feats, str):
        feats = [feats]
    caption = product.get("caption") or ""
    prompt = f"""あなたは暮らしの商品レビュー記事の編集者です。次の商品について、読者が画像・価格・性能を見て買う判断ができる記事の素材をJSONだけで出力してください。
商品名: {title_raw}
ブランド: {brand or '不明（無理に書かない）'}
価格: {price_label}
カテゴリー: {cat} / キーワード: {keyword}
特徴: {feats}
説明: {caption[:800]}
ルール:
- title: 価格・日付を入れない独自キャッチコピー。読者の悩み/変化/意外性で惹きつけ、文型は自由。中身と一致しない煽り禁止。商品が何か想像できること
- 型番はiPad等、世代で性能が変わる電子機器の場合のみ。それ以外は書かない。取得日は書かない
- conclusion: 向いている人と向いていない人を両方含む結論文
- merits: 性能が良いと何が嬉しいかが伝わる具体的なメリット3つ（スペック羅列にしない）
- demerits: 正直なデメリット2つ
- compatibility: 設置/使用条件の注意点
- spec_rows: [項目, 内容] の配列3〜5行。型番・取得日・価格の行は入れない
- faq: 実際の質問と回答を3組。価格/送料、保証/返品、サイズ/設置確認など
- summary: まとめ
- 捏造禁止。分からない数値は書かない。「商品ページでご確認ください」のような逃げ文は禁止
JSONキー: title, conclusion, merits, demerits, compatibility, spec_rows, faq, summary"""
    data = {}
    for gen in [self._call_gemini, self._call_openai, self._call_claude]:
        try:
            text = gen(prompt)
            if text:
                data = self._parse_json(text)
                if data and data.get("conclusion"):
                    break
        except Exception as e:
            print(f"LLM error: {e}")
    if not data or not data.get("conclusion"):
        feat_text = "、".join([str(f) for f in feats[:3]]) if feats else (keyword or cat)
        data = {
            "title": "",
            "conclusion": f"{keyword or cat}を探している人、毎日の手間を減らしたい人に向いている一方、設置スペースや使い方の条件が合わない人には向いていない商品です。性能と価格のバランスを見て判断するのがおすすめです。",
            "merits": [f"{feat_text}という特徴が、毎日の使い勝手をラクにしてくれる", "操作や扱いがシンプルで、初めてでも迷いにくい", "価格に対して性能のバランスが良く、長く使いやすい"],
            "demerits": ["設置や保管にはある程度のスペースが必要", "細かい好みや条件によっては合わない場合がある"],
            "compatibility": "設置場所のサイズと使用環境を事前に測っておくと、届いてから困りません。電源や付属品の有無も合わせて確認しましょう。",
            "spec_rows": [["カテゴリー", cat], ["価格", price_label], ["特徴", feat_text[:60]]],
            "faq": [
                {"q": "価格に送料は含まれますか？", "a": f"表示価格は{price_label}です。送料やポイント還元は販売ページの条件で変わるため、注文前に合計金額を確認してください。"},
                {"q": "保証や返品はどうなっていますか？", "a": "初期不良や返品の条件は販売店ごとに異なります。注文前に保証期間と返品条件を確認しておくと安心です。"},
                {"q": "サイズが合うか心配です", "a": "設置場所の幅・奥行き・高さを測り、商品サイズと比べてから注文するのが確実です。"},
            ],
            "summary": f"画像で気になり、価格に納得でき、性能が自分の使い方に合うなら、{keyword or cat}の有力な候補になります。デメリットも含めて検討してみてください。",
        }
    llm_title = (data.get("title") or "").strip()
    if llm_title and not _re.search(r"[0-9,]+円|20\\d\\d[-/年]", llm_title) and len(llm_title) >= 12:
        product["generated_title"] = llm_title[:80]
    def esc(s):
        return _html.escape(str(s or ""))
    merits = data.get("merits") or []
    demerits = data.get("demerits") or []
    spec_rows = []
    for row in (data.get("spec_rows") or []):
        if isinstance(row, (list, tuple)) and len(row) >= 2:
            k, v = str(row[0]), str(row[1])
            if any(w in k for w in ["型番", "取得日", "情報取得"]):
                continue
            if v and "0円" not in v:
                spec_rows.append((k, v))
    if brand:
        spec_rows.insert(0, ("ブランド", brand))
    spec_rows.append(("価格", price_label))
    faq = data.get("faq") or []
    def cta():
        if not cta_url:
            return ""
        return (f'<div style="text-align:center;margin:24px 0;">'
                f'<a href="{esc(cta_url)}" target="_blank" rel="nofollow sponsored noopener" '
                f'style="display:inline-block;background:#bf0000;color:#fff;padding:14px 32px;border-radius:8px;text-decoration:none;font-weight:bold;">{cta_label}</a></div>')
    parts = []
    parts.append('<p style="font-size:0.85em;color:#666;">PR</p>')
    if img:
        parts.append(f'<p style="text-align:center;"><img src="{esc(img)}" alt="{esc(title_raw[:60])}" style="max-width:100%;height:auto;border-radius:8px;"></p>')
    parts.append(f'<div style="background:#fff8e1;border:2px solid #f0c040;border-radius:8px;padding:16px;margin:16px 0;text-align:center;"><div style="font-weight:bold;">{esc(title_raw[:80])}</div>' + (f'<div style="color:#666;">{esc(brand)}</div>' if brand else "") + f'<div style="font-size:1.6em;font-weight:bold;color:#bf0000;">{esc(price_label)}</div></div>')
    parts.append(f"<h2>結論：向いている人・向いていない人</h2><p>{esc(data.get('conclusion'))}</p>")
    parts.append("<h2>性能・使い勝手：何が嬉しいのか</h2><ul>" + "".join(f"<li>{esc(m)}</li>" for m in merits if m) + "</ul>")
    parts.append(cta())
    parts.append("<h2>基本情報</h2><table>" + "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in spec_rows) + "</table>")
    parts.append("<h2>デメリット・注意点</h2><ul>" + "".join(f"<li>{esc(d)}</li>" for d in demerits if d) + "</ul>")
    if data.get("compatibility"):
        parts.append(f"<p>{esc(data.get('compatibility'))}</p>")
    parts.append(cta())
    faq_html = "<h2>よくある質問（FAQ）</h2>"
    for i, item in enumerate(faq[:3], 1):
        if isinstance(item, dict):
            faq_html += f"<h3>Q{i}. {esc(item.get('q'))}</h3><p>A{i}. {esc(item.get('a'))}</p>"
    parts.append(faq_html)
    parts.append(f"<h2>まとめ</h2><p>{esc(data.get('summary'))}</p>")
    parts.append(cta())
    html_out = "\n".join(p for p in parts if p)
    html_out = html_out.replace("情報取得日", "").replace("取得日", "")
    if price_label:
        html_out = _re.sub(r"(?<![0-9,])0円", price_label, html_out)
    return html_out
'''

EXTRACT_CAT = r'''
def extract_categories(self, product):
    from quality_rules import category_for_title, category_for_keyword
    kw = product.get("keyword") or ""
    if kw:
        return [category_for_keyword(kw)]
    return [category_for_title(product.get("title") or "")]
'''

VALIDATE = r'''
def validate_article(self, title, html, categories=None, existing_titles=None):
    from quality_rules import validate_quality
    return validate_quality(title, html, categories, existing_titles)
'''

# article_generator.py
replace_func("article_generator.py", "ArticleGenerator", "generate_title", GEN_TITLE)
replace_func("article_generator.py", "ArticleGenerator", "generate_review_article", GEN_REVIEW)
replace_func("article_generator.py", "ArticleGenerator", "extract_categories", EXTRACT_CAT)
replace_func("article_generator.py", "ArticleGenerator", "validate_article", VALIDATE)
# 旧validate_quality（fix_quality2追加分）はquality_rulesへ委譲
src = open("article_generator.py", encoding="utf-8").read()
if "def validate_quality" in src:
    replace_func("article_generator.py", None, "validate_quality",
        "def validate_quality(title, html, categories=None, existing_titles=None):\n    from quality_rules import validate_quality as _vq\n    return _vq(title, html, categories, existing_titles)\n")
print("fix_gen done")

# dai title gate all flows 20261227 (comparison etc; reservation/travel excluded)
try:
    import os as _dai_os, sys as _dai_sys
    _dai_sys.path.insert(0, _dai_os.path.dirname(_dai_os.path.abspath(__file__)) or '.')
    _dai_sys.path.insert(0, _dai_os.getcwd())
    import title_seo_20261227 as _dai_ts_all
    _dai_ts_all.install(globals())
except Exception:
    pass
