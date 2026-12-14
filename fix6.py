# -*- coding: utf-8 -*-
"""fix3を実コード（インデント8/カンマ）に合わせて修正して実行 + draft/repair"""
src = open("fix3.py", encoding="utf-8").read()
repls = [
    (r"rakuten_url, rakuten_img = fetch_rakuten_info\(.*?\n.*?\n",
     r"rakuten_url, rakuten_img = fetch_rakuten_info\(.*?\n.*?\n.*?\n"),
    (r"article_content = article_content \+ r_cta\n",
     r"article_content = article_content \+ .*?r_cta\n"),
    ("target_item['existing_titles'] = recent_titles\\n    title = article_gen.generate_title",
     "target_item['existing_titles'] = recent_titles\\n        title = article_gen.generate_title"),
    (r"fetched_date=fetched_date\n    \)\n",
     r"fetched_date=fetched_date,\n        \)\n"),
    ("\\n    if target_item.get('generated_title'):\\n        title",
     "\\n        if target_item.get('generated_title'):\\n            title"),
    ('sub(P, "categories=categories, fetched_date=fetched_date", "categories=categories, existing_titles=recent_titles")',
     'sub(P, "categories=categories,\\n            fetched_date=fetched_date", "categories=categories, existing_titles=recent_titles")'),
]
for old, new in repls:
    if old in src:
        src = src.replace(old, new); print("fix3 corrected:", old[:60])
    else:
        print("fix3 correction MISS:", old[:80])
exec(src, globals())

D = "draft_poster.py"
sub(D, "if code and code not in cached_codes:",
       "if code and code not in cached_codes and (item.get('review_count') or 0) >= 20 and (item.get('review_rate') or 0) >= 4.0 and item.get('price') and item.get('images'):")
sub(D, """        title, html = formatter.generate_article(
            item=item,
            placeholder_affiliate_url=affiliate_url,
        )""",
       """        title, html = formatter.generate_article(
            item=item,
            placeholder_affiliate_url=affiliate_url,
        )
        from quality_rules import validate_quality, category_for_title
        _cat = item.get('category') or category_for_title(item.get('name',''))
        _errors = validate_quality(title, html, [_cat])
        if _errors:
            print(f"品質ゲート不合格のため下書き投稿を中止: {_errors}"); continue""")
sub(D, "is_draft=True\n        )", "is_draft=True, categories=[_cat]\n        )")

R = "repair_hatena2.py"
sub(R, "items = [i for i in researcher.fetch_yahoo_items() if (i.get(\"review_count\") or 0) >= 20 and (i.get(\"review_rate\") or 0) >= 4.0 and i.get(\"price\") and (i.get(\"images\") or i.get(\"image_url\"))]",
       "_pool = []\n            for _ in range(5):\n                _pool += researcher.search_items(researcher.get_random_query('mono'), hits=20)\n            items = [i for i in _pool if (i.get('review_count') or 0) >= 20 and (i.get('review_rate') or 0) >= 4.0 and i.get('price') and i.get('images')]")
print("fix6 done")
