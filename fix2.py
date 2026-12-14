# -*- coding: utf-8 -*-
"""はてな実物APIに合わせた第2パッチ"""
import ast, re

def replace_func(path, class_name, func_name, new_src):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src); lines = src.splitlines(True); target = None
    for node in tree.body:
        if class_name and isinstance(node, ast.ClassDef) and node.name == class_name:
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef) and sub.name == func_name:
                    target = sub
        elif not class_name and isinstance(node, ast.FunctionDef) and node.name == func_name:
            target = node
    if target is None:
        print(f"NOT FOUND {path} {class_name}.{func_name}"); return False
    indent = " " * target.col_offset
    body = "".join(indent + ln if ln.strip() else ln for ln in new_src.strip().splitlines(True))
    if not body.endswith("\n"): body += "\n"
    open(path, "w", encoding="utf-8").write("".join(lines[:target.lineno-1]) + body + "".join(lines[target.end_lineno:]))
    print(f"replaced {path} {class_name}.{func_name}"); return True

def sub(path, old, new):
    src = open(path, encoding="utf-8").read()
    if old in src:
        open(path, "w", encoding="utf-8").write(src.replace(old, new)); print(f"sub ok {path}: {old[:60]}")
    else:
        print(f"sub MISS {path}: {old[:90]}")

def regex_sub(path, pattern, repl, flags=0):
    src = open(path, encoding="utf-8").read()
    new, n = re.subn(pattern, lambda m: repl, src, flags=flags)
    if n:
        open(path, "w", encoding="utf-8").write(new); print(f"regex ok {path} x{n}: {pattern[:60]}")
    else:
        print(f"regex MISS {path}: {pattern[:90]}")

P = "amazon_hatena_poster.py"
sub(P, "item.get('itemCaption')", "it.get('itemCaption')")
sub(P, "item.get('reviewCount',0)", "it.get('reviewCount',0)")
sub(P, "item.get('reviewAverage',0)", "it.get('reviewAverage',0)")
sub(P, '"brand": it.get("shopName", ""),', '"brand": __import__("quality_rules").extract_brand(name), "shop_name": it.get("shopName", ""),')
sub(P, '"category": search_keywords.split()[0],', '"category": __import__("quality_rules").category_for_keyword(search_keywords), "keyword": search_keywords, "cta_mode": ("amazon" if slot_type == "amazon_search_sub" else "rakuten"), "review_count": it.get("reviewCount", 0), "review_average": it.get("reviewAverage", 0),')
# 商品フィルタ: レビュー閾値・価格・画像・ジャンル外・キーワード一致
sub(P, "            if name and r_url:",
       """            if not (name and r_url):
                continue
            if not price_val or price_val <= 0 or not img:
                continue
            if (it.get("reviewCount") or 0) < 30 or (it.get("reviewAverage") or 0) < 4.0:
                continue
            if any(w in name for w in __import__("quality_rules").BANNED_ITEM_WORDS):
                continue
            if search_keywords not in name and search_keywords not in (it.get("itemCaption") or ""):
                continue
            if True:""")
sub(P, 'fallback_keywords = [search_keywords, "家電", "デスク", "キッチン"]',
       'from quality_rules import KEYWORD_CATEGORIES as _KC3\n            fallback_keywords = [search_keywords] + list(_KC3.keys())')
# 別商品再検索を廃止
regex_sub(P, r"rakuten_url, rakuten_img = fetch_rakuten_info\([^)]*\)",
          "rakuten_url, rakuten_img = target_item.get('rakuten_url'), target_item.get('image_url')")
# 追加楽天CTA削除
regex_sub(P, r"    if target_item\.get\(\"rakuten_url\"\) and target_item\[\"rakuten_url\"\] not in article_content:\n.*?article_content = article_content \+ r_cta\n", "", re.S)
# タイトル
sub(P, "title = article_gen.generate_title(target_item, fetched_date)",
       "target_item['existing_titles'] = recent_titles\n    title = article_gen.generate_title(target_item, existing_titles=recent_titles)")
regex_sub(P, r"(article_content = article_gen\.generate_review_article\(.*?fetched_date=fetched_date\))\n",
          "article_content = article_gen.generate_review_article(target_item, image_url=rakuten_img, recent_entries=recent_entries, fetched_date=fetched_date)\n    if target_item.get('generated_title'):\n        title = target_item['generated_title']\n", re.S)
sub(P, "categories=categories, fetched_date=fetched_date", "categories=categories, existing_titles=recent_titles")

# ---------- Yahoo formatter ----------
FORMATTER = r'''
def generate_article(self, item, placeholder_affiliate_url=""):
    import html as _html, re as _re
    from urllib.parse import quote as _quote
    from quality_rules import category_for_title, extract_brand
    name = item.get("clean_name") or item.get("name", "")
    price_val = int(_re.sub(r"[^0-9]", "", str(item.get("price") or 0)) or 0)
    price_label = f"{price_val:,}円" if price_val else ""
    brand = extract_brand(name)
    cat = category_for_title(name)
    img = ""
    if item.get("images"):
        img = item["images"][0]
    img = img or item.get("image_url") or item.get("image") or ""
    yahoo_url = placeholder_affiliate_url or item.get("url") or ""
    amazon_url = "https://www.amazon.co.jp/s?k=" + _quote(name[:60]) + "&tag=mattan0290c-22"
    prompt = f"""暮らしの商品レビュー記事の素材をJSONだけで出力してください。商品名:{name} 価格:{price_label} カテゴリー:{cat} 説明:{(item.get('description') or '')[:600]}
ルール:titleは価格・日付なし独自キャッチコピー(悩み/変化/意外性、煽り禁止)。型番は世代で性能が変わる電子機器のみ、取得日は書かない。meritsは性能が良いと何が嬉しいか3つ。demerits2つ。faqは実際の質問と回答3組。捏造禁止。
JSONキー:title,hook,merits,demerits,faq,summary"""
    data = {}
    try:
        text = self._call_gemini(prompt)
        if text:
            data = self._parse_llm_json(text) or {}
    except Exception as e:
        print(f"formatter LLM error: {e}")
    if not data.get("hook"):
        data = {"title": "", "hook": f"{cat}を探していて性能と価格のバランスで迷っている人に向いている一方、設置条件が合わない人には向いていない商品です。",
                "merits": ["毎日の使い勝手がラクになる性能面の工夫がある", "扱いがシンプルで初めてでも迷いにくい", "価格に対して長く使いやすいバランス"],
                "demerits": ["設置や保管にはスペースが必要", "条件によっては合わない場合がある"],
                "faq": [{"q": "送料はかかりますか？", "a": f"表示価格は{price_label}です。送料は販売ページの条件で変わるため注文前に合計を確認してください。"},
                        {"q": "保証や返品は？", "a": "条件は販売店ごとに異なります。注文前に保証期間と返品条件を確認してください。"},
                        {"q": "サイズが合うか心配です", "a": "設置場所を測って商品サイズと比べてから注文するのが確実です。"}],
                "summary": "画像・価格・性能の3点が自分の使い方に合うなら有力な候補です。デメリットも含めて検討してみてください。"}
    title = (data.get("title") or "").strip()
    if not title or _re.search(r"[0-9,]+円", title) or len(title) < 12:
        from article_generator import ArticleGenerator
        title = ArticleGenerator().generate_title({"title": name, "category": cat})
    item["generated_title"] = title
    item["category"] = cat
    def esc(s): return _html.escape(str(s or ""))
    def cta(url, label):
        return f'<div style="text-align:center;margin:24px 0;"><a href="{esc(url)}" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#bf0000;color:#fff;padding:14px 32px;border-radius:8px;text-decoration:none;font-weight:bold;">{label}</a></div>' if url else ""
    parts = ['<p style="font-size:0.85em;color:#666;">PR</p>']
    if img:
        parts.append(f'<p style="text-align:center;"><img src="{esc(img)}" alt="{esc(name[:60])}" style="max-width:100%;height:auto;border-radius:8px;"></p>')
    parts.append(f'<div style="background:#fff8e1;border:2px solid #f0c040;border-radius:8px;padding:16px;margin:16px 0;text-align:center;"><div style="font-weight:bold;">{esc(name[:80])}</div>' + (f'<div style="color:#666;">{esc(brand)}</div>' if brand else "") + f'<div style="font-size:1.6em;font-weight:bold;color:#bf0000;">{esc(price_label)}</div></div>')
    parts.append(f"<h2>結論：向いている人・向いていない人</h2><p>{esc(data.get('hook'))}</p>")
    parts.append("<h2>性能・使い勝手：何が嬉しいのか</h2><ul>" + "".join(f"<li>{esc(m)}</li>" for m in (data.get('merits') or []) if m) + "</ul>")
    parts.append(cta(yahoo_url, "Yahoo!ショッピングでチェックする"))
    parts.append("<h2>デメリット・注意点</h2><ul>" + "".join(f"<li>{esc(d)}</li>" for d in (data.get('demerits') or []) if d) + "</ul>")
    parts.append(cta(amazon_url, "Amazonでチェックする"))
    faq_html = "<h2>よくある質問（FAQ）</h2>"
    for i, qa in enumerate((data.get('faq') or [])[:3], 1):
        if isinstance(qa, dict):
            faq_html += f"<h3>Q{i}. {esc(qa.get('q'))}</h3><p>A{i}. {esc(qa.get('a'))}</p>"
    parts.append(faq_html)
    parts.append(f"<h2>まとめ</h2><p>{esc(data.get('summary'))}</p>")
    parts.append(cta(yahoo_url, "Yahoo!ショッピングでチェックする"))
    return title, "\n".join(p for p in parts if p)
'''
replace_func("article_formatter.py", "DraftArticleFormatter", "generate_article", FORMATTER)

# ---------- draft_poster ----------
D = "draft_poster.py"
sub(D, "for item in researcher.fetch_yahoo_items():",
       "for item in [i for i in researcher.fetch_yahoo_items() if (i.get('review_count') or 0) >= 20 and (i.get('review_rate') or 0) >= 4.0 and i.get('price') and (i.get('images') or i.get('image_url'))]:")
sub(D, "title, html_content = formatter.generate_article(item, affiliate_url)",
       """title, html_content = formatter.generate_article(item, affiliate_url)
        from quality_rules import validate_quality, category_for_title
        _cat = item.get('category') or category_for_title(item.get('name',''))
        _errors = validate_quality(title, html_content, [_cat])
        if _errors:
            print(f"品質ゲート不合格のため下書き投稿を中止: {_errors}"); continue""")
sub(D, 'categories=["Yahoo!ショッピング", "厳選アイテム"]', 'categories=[_cat]')
print("fix2 done")
