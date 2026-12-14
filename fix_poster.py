# -*- coding: utf-8 -*-
"""はてな投稿側・Yahoo下書き・監査の根本修正パッチ（fix_gen適用後に実行）"""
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
        open(path, "w", encoding="utf-8").write(src.replace(old, new)); print(f"sub ok {path}: {old[:50]}")
    else:
        print(f"sub MISS {path}: {old[:80]}")

def regex_sub(path, pattern, repl, flags=0):
    src = open(path, encoding="utf-8").read()
    new, n = re.subn(pattern, repl if '\\1' in repl else (lambda m: repl), src, flags=flags)
    if n:
        open(path, "w", encoding="utf-8").write(new); print(f"regex ok {path} x{n}: {pattern[:50]}")
    else:
        print(f"regex MISS {path}: {pattern[:80]}")

# ---------- article_generator シグネチャ整合 ----------
G = "article_generator.py"
sub(G, "def generate_title(self, product, existing_titles=None):",
       "def generate_title(self, product, existing_titles=None, *args, **kwargs):")
sub(G, "    existing = existing_titles or product.get(\"existing_titles\") or []",
       "    existing = existing_titles if isinstance(existing_titles, list) else (product.get('existing_titles') or [])")
sub(G, "def generate_review_article(self, product, keyword=\"\", category=\"\"):",
       "def generate_review_article(self, product, keyword='', category='', image_url=None, recent_entries=None, fetched_date=None, **kw):")
sub(G, "    mode = product.get(\"cta_mode\") or \"rakuten\"",
       "    if image_url: product['image_url'] = image_url\n        keyword = keyword or product.get('keyword') or ''\n        mode = product.get('cta_mode') or 'rakuten'")
sub(G, "for gen in [self._call_gemini, self._call_openai, self._call_claude]:",
       "for gen in [self._generate_with_groq, self._generate_with_github_models, self._generate_with_gemini, self._generate_with_openrouter]:")
sub(G, """                text = gen(prompt)
                if text:
                    data = self._parse_json(text)""",
       """                text = gen(prompt)
                if text:
                    import json as _json
                    m = _re.search(r'\\{.*\\}', text, _re.S)
                    data = _json.loads(m.group(0)) if m else {}""")
sub(G, """            if isinstance(row, (list, tuple)) and len(row) >= 2:
                k, v = str(row[0]), str(row[1])""",
       """            if isinstance(row, dict):
                k, v = str(row.get('label') or row.get('key') or ''), str(row.get('value') or '')
            elif isinstance(row, (list, tuple)) and len(row) >= 2:
                k, v = str(row[0]), str(row[1])
            else:
                continue""")
sub(G, "faq = data.get(\"faq\") or []", "faq = data.get('faq') or data.get('faqs') or []")

VALIDATE = r'''
def validate_article(self, title=None, html=None, categories=None, existing_titles=None, html_content=None, item=None, fetched_date=None, **kw):
    from quality_rules import validate_quality
    errors = validate_quality(title or "", html_content or html or "", categories, existing_titles)
    return (len(errors) == 0, errors)
'''
replace_func(G, "ArticleGenerator", "validate_article", VALIDATE)

EXTRACT = r'''
def extract_categories_and_tags(self, product, cat_type=None):
    from quality_rules import category_for_keyword, category_for_title
    kw = product.get("keyword") or ""
    if kw:
        return [category_for_keyword(kw)]
    return [category_for_title(product.get("title") or "")]
'''
replace_func(G, "ArticleGenerator", "extract_categories_and_tags", EXTRACT)

# ---------- amazon_hatena_poster ----------
P = "amazon_hatena_poster.py"
FETCH = r'''
def fetch_rakuten_items(keyword, app_id, access_key, affiliate_id, hits=30):
    from quality_rules import BANNED_ITEM_WORDS
    params = {
        "applicationId": app_id, "accessKey": access_key, "affiliateId": affiliate_id,
        "keyword": keyword, "hits": hits, "format": "json", "formatVersion": 2,
        "sort": "-reviewCount", "imageFlag": 1,
    }
    try:
        r = requests.get(RAKUTEN_API_URL, params=params, timeout=20)
        if r.status_code != 200:
            print(f"楽天APIエラー: {r.status_code} {r.text[:200]}"); return []
        items = r.json().get("Items", [])
        out = []
        for it in items:
            name = it.get("itemName", "")
            price = it.get("itemPrice") or 0
            rc = it.get("reviewCount") or 0
            ra = it.get("reviewAverage") or 0
            img = ""
            for im in (it.get("mediumImageUrls") or []):
                img = im.get("imageUrl", "") if isinstance(im, dict) else str(im)
                if img: break
            if not name or not price or price <= 0 or not img:
                continue
            if rc < 30 or ra < 4.0:
                continue
            if any(w in name for w in BANNED_ITEM_WORDS):
                continue
            if keyword not in name and keyword not in (it.get("itemCaption") or ""):
                continue
            it["_image"] = img
            out.append(it)
        out.sort(key=lambda x: x.get("reviewCount", 0), reverse=True)
        print(f"楽天API: {keyword} 候補{len(items)}件→閾値通過{len(out)}件")
        return out
    except Exception as e:
        print(f"楽天API例外: {e}"); return []
'''
replace_func(P, None, "fetch_rakuten_items", FETCH)
# トレンド/フォールバックキーワードを既存ジャンルに置換
regex_sub(P, r"trending_keywords = \[.*?\]\n", "from quality_rules import KEYWORD_CATEGORIES as _KC\n    trending_keywords = list(_KC.keys())\n", re.S)
sub(P, 'fallback_keywords = ["家電", "デスク", "キッチン", "収納", "ガジェット"]',
       'from quality_rules import KEYWORD_CATEGORIES as _KC2; fallback_keywords = list(_KC2.keys())')
sub(P, '"hits": 10,', '"hits": 30,')
# 商品dict: ブランド=ショップ名をやめ、カテゴリー/keyword/cta_modeを正しく
sub(P, '"brand": item.get("shopName", ""),', '"brand": __import__("quality_rules").extract_brand(item.get("itemName", "")), "shop_name": item.get("shopName", ""),')
sub(P, '"model": item.get("itemCode", ""),', '"model": "",')
regex_sub(P, r'"features": \[.*?\],', '"features": [(item.get("itemCaption") or "")[:120], f"レビュー{item.get(\'reviewCount\',0)}件・評価{item.get(\'reviewAverage\',0)}"],', re.S)
sub(P, '"image_url": image_url,', '"image_url": item.get("_image") or image_url, "keyword": keyword, "category": __import__("quality_rules").category_for_keyword(keyword), "cta_mode": ("amazon" if slot_type == "amazon_search_sub" else "rakuten"), "review_count": item.get("reviewCount", 0), "review_average": item.get("reviewAverage", 0),')
# fetch_rakuten_infoによる別商品への差し替えを廃止（CTA/画像不一致の根本原因）
regex_sub(P, r"rakuten_info = fetch_rakuten_info\(.*?\n.*?rakuten_img = .*?\n", "rakuten_url = target_item.get('rakuten_url') or ''\n    rakuten_img = target_item.get('image_url') or ''\n", re.S)
# 追加楽天CTAブロック削除（CTA超過・ラベル不一致防止）
regex_sub(P, r"    if rakuten_url and rakuten_url not in html_content:.*?html_content = html_content \+ extra_cta\n", "", re.S)
# タイトル: LLM生成タイトル優先、同日文型重複チェックへ既存タイトルを渡す
sub(P, "title = generator.generate_title(target_item, fetched_date)",
       "target_item['existing_titles'] = recent_titles\n    title = generator.generate_title(target_item, existing_titles=recent_titles)")
sub(P, "html_content = generator.generate_review_article(",
       "html_content = generator.generate_review_article(")
regex_sub(P, r"(html_content = generator\.generate_review_article\(.*?\n.*?\))\n", r"\1\n    if target_item.get('generated_title'):\n        title = target_item['generated_title']\n", re.S)
sub(P, "categories=categories, fetched_date=fetched_date", "categories=categories, existing_titles=recent_titles")

# ---------- article_formatter (Yahoo) ----------
F = "article_formatter.py"
FORMATTER = r'''
def generate_article(self, item, research_data):
    import html as _html, re as _re
    from quality_rules import category_for_title, extract_brand
    name = item.get("name", "")
    price_raw = item.get("price") or 0
    price_val = int(_re.sub(r"[^0-9]", "", str(price_raw)) or 0)
    price_label = f"{price_val:,}円" if price_val else ""
    brand = extract_brand(name)
    cat = category_for_title(name)
    prompt = f"""暮らしの商品レビュー記事の素材をJSONだけで出力してください。
商品名: {name}\n価格: {price_label}\nカテゴリー: {cat}\n説明: {(item.get('description') or '')[:600]}\n調査: {str(research_data)[:600]}
ルール: titleは価格・日付なしの独自キャッチコピー（悩み/変化/意外性、煽り禁止）。型番は世代で性能が変わる電子機器のみ、取得日は書かない。meritsは性能が良いと何が嬉しいか3つ。demerits2つ。faqは実際の質問と回答3組。捏造禁止。
JSONキー: title, hook, merits, demerits, faq, summary"""
    data = {}
    try:
        text = self._call_gemini(prompt)
        if text:
            data = self._parse_llm_json(text) or {}
    except Exception as e:
        print(f"formatter LLM error: {e}")
    if not data.get("hook"):
        data = {
            "title": "", "hook": f"{cat}を探していて、性能と価格のバランスで迷っている人に向いている一方、設置条件が合わない人には向いていない商品です。",
            "merits": ["毎日の使い勝手がラクになる性能面の工夫がある", "扱いがシンプルで初めてでも迷いにくい", "価格に対して長く使いやすいバランス"],
            "demerits": ["設置や保管にはスペースが必要", "条件によっては合わない場合がある"],
            "faq": [{"q": "送料はかかりますか？", "a": f"表示価格は{price_label}です。送料は販売ページの条件で変わるため注文前に合計を確認してください。"},
                    {"q": "保証や返品は？", "a": "条件は販売店ごとに異なります。注文前に保証期間と返品条件を確認してください。"},
                    {"q": "サイズが合うか心配です", "a": "設置場所を測って商品サイズと比べてから注文するのが確実です。"}],
            "summary": "画像・価格・性能の3点が自分の使い方に合うなら有力な候補です。デメリットも含めて検討してみてください。",
        }
    title = (data.get("title") or "").strip()
    if not title or _re.search(r"[0-9,]+円", title) or len(title) < 12:
        from article_generator import ArticleGenerator
        title = ArticleGenerator().generate_title({"title": name, "category": cat})
    item["generated_title"] = title
    item["category"] = cat
    def esc(s): return _html.escape(str(s or ""))
    yahoo_url = item.get("url") or ""
    amazon_url = item.get("amazon_url") or ""
    if amazon_url and "amazon.co.jp" not in amazon_url:
        amazon_url = ""
    def cta(url, label):
        if not url: return ""
        return f'<div style="text-align:center;margin:24px 0;"><a href="{esc(url)}" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#bf0000;color:#fff;padding:14px 32px;border-radius:8px;text-decoration:none;font-weight:bold;">{label}</a></div>'
    parts = ['<p style="font-size:0.85em;color:#666;">PR</p>']
    if item.get("image_url"):
        parts.append(f'<p style="text-align:center;"><img src="{esc(item["image_url"])}" alt="{esc(name[:60])}" style="max-width:100%;height:auto;border-radius:8px;"></p>')
    parts.append(f'<div style="background:#fff8e1;border:2px solid #f0c040;border-radius:8px;padding:16px;margin:16px 0;text-align:center;"><div style="font-weight:bold;">{esc(name[:80])}</div>' + (f'<div style="color:#666;">{esc(brand)}</div>' if brand else "") + f'<div style="font-size:1.6em;font-weight:bold;color:#bf0000;">{esc(price_label)}</div></div>')
    parts.append(f"<h2>結論：向いている人・向いていない人</h2><p>{esc(data.get('hook'))}</p>")
    parts.append("<h2>性能・使い勝手：何が嬉しいのか</h2><ul>" + "".join(f"<li>{esc(m)}</li>" for m in (data.get('merits') or []) if m) + "</ul>")
    parts.append(cta(yahoo_url, "Yahoo!ショッピングでチェックする"))
    parts.append("<h2>デメリット・注意点</h2><ul>" + "".join(f"<li>{esc(d)}</li>" for d in (data.get('demerits') or []) if d) + "</ul>")
    if amazon_url:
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
replace_func(F, "ArticleFormatter", "generate_article", FORMATTER)

# ---------- draft_poster (Yahoo) ----------
D = "draft_poster.py"
sub(D, "items = researcher.fetch_yahoo_items()",
       "items = [i for i in researcher.fetch_yahoo_items() if (i.get('review_count') or 0) >= 20 and (i.get('review_rate') or 0) >= 4.0 and i.get('price') and i.get('image_url')]")
sub(D, "title, html_content = formatter.generate_article(item, research_data)",
       """title, html_content = formatter.generate_article(item, research_data)
    from quality_rules import validate_quality, category_for_title
    _cat = item.get('category') or category_for_title(item.get('name',''))
    _errors = validate_quality(title, html_content, [_cat])
    if _errors:
        print(f"品質ゲート不合格のため下書き投稿を中止: {_errors}"); return""")
sub(D, "api.post_entry(title=title, content=html_content, draft=True)",
       "api.post_entry(title=title, content=html_content, draft=True, categories=[_cat])")
print("fix_poster done")
