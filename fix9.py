import pathlib
def patch(path, pairs):
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old in s:
            s = s.replace(old, new, 1)
            print(path, 'OK', old[:50])
        else:
            print(path, 'MISS', old[:50])
    p.write_text(s, encoding='utf-8')
patch('article_generator.py', [
    ('"title": "",', '"title": "", "_fallback": True,'),
    ('llm_title = str(data.get("title") or "").strip()', 'product["llm_failed"] = bool(data.get("_fallback"))' + chr(10) + '        llm_title = str(data.get("title") or "").strip()'),
])
patch('repair_hatena2.py', [
    ('html = gen.generate_review_article(product, image_url=product["image_url"])', 'html = gen.generate_review_article(product, image_url=product["image_url"])' + chr(10) + '            if product.get("llm_failed"):' + chr(10) + '                print("LLM failed, skip product"); continue'),
])
patch('amazon_hatena_poster.py', [
    ('title = target_item.get("generated_title") or article_gen.generate_title(target_item, existing_titles=recent_titles)', 'if target_item.get("llm_failed"):' + chr(10) + '            print("LLM failed, skip product"); continue' + chr(10) + '        title = target_item.get("generated_title") or article_gen.generate_title(target_item, existing_titles=recent_titles)'),
])
print('fix9 done')
