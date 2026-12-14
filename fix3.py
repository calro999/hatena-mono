# -*- coding: utf-8 -*-
"""はてな第3パッチ（実物インデント/変数名対応）"""
import ast, re

def replace_func(path, class_name, func_name, new_src):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src); lines = src.splitlines(True); target = None
    for node in tree.body:
        if class_name and isinstance(node, ast.ClassDef) and node.name == class_name:
            for sub in node.body:
                if isinstance(sub, ast.FunctionDef) and sub.name == func_name:
                    target = sub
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
sub(P, '"brand": it.get("shopName", "楽天市場"),', '"brand": __import__("quality_rules").extract_brand(name), "shop_name": it.get("shopName", ""),')
sub(P, '"category": kw.split()[0],', '"category": __import__("quality_rules").category_for_keyword(kw), "keyword": kw, "cta_mode": ("amazon" if slot == "amazon_search_sub" else "rakuten"), "review_count": it.get("reviewCount", 0), "review_average": it.get("reviewAverage", 0),')
# フィルタ（実インデント20/24）
sub(P, "                    if name and r_url:",
       """                    if not (name and r_url):
                        continue
                    if not price_val or price_val <= 0 or not r_img:
                        continue
                    if (it.get("reviewCount") or 0) < 30 or (it.get("reviewAverage") or 0) < 4.0:
                        continue
                    if any(w in name for w in __import__("quality_rules").BANNED_ITEM_WORDS):
                        continue
                    if kw not in name and kw not in (it.get("itemCaption") or ""):
                        continue
                    if True:""")
sub(P, 'for kw in [search_keywords, "家電", "デスク", "キッチン"]:',
       'for kw in [search_keywords] + list(__import__("quality_rules").KEYWORD_CATEGORIES.keys()):')
regex_sub(P, r"rakuten_url, rakuten_img = fetch_rakuten_info\(.*?\n.*?\n",
          "rakuten_url, rakuten_img = target_item.get('rakuten_url'), target_item.get('image_url')\n", re.S)
regex_sub(P, r"    if target_item\.get\(\"rakuten_url\"\) and target_item\[\"rakuten_url\"\] not in article_content:\n.*?article_content = article_content \+ r_cta\n", "", re.S)
sub(P, "title = article_gen.generate_title(target_item, fetched_date)",
       "target_item['existing_titles'] = recent_titles\n    title = article_gen.generate_title(target_item, existing_titles=recent_titles)")
regex_sub(P, r"article_content = article_gen\.generate_review_article\(.*?fetched_date=fetched_date\n    \)\n",
          "article_content = article_gen.generate_review_article(target_item, image_url=rakuten_img, recent_entries=recent_entries, fetched_date=fetched_date)\n    if target_item.get('generated_title'):\n        title = target_item['generated_title']\n", re.S)
sub(P, "categories=categories, fetched_date=fetched_date", "categories=categories, existing_titles=recent_titles")

# Yahoo formatter/draft はfix2の該当部分を実行
src2 = open("fix2.py", encoding="utf-8").read()
start = src2.index("FORMATTER = ")
exec(src2[start:], globals())
print("fix3 done")
