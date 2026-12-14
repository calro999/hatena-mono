import pathlib, re
p = pathlib.Path('article_generator.py')
s = p.read_text(encoding='utf-8')
orig = s
# Objective, non-experience system prompt
s = re.sub(r'あなたは個人ブロガーです[^\"]*', 'あなたは商品情報を客観的に紹介する編集者です。体験談・一人称・購入したふりは禁止。商品データにない価格・仕様・レビュー数値は書かない。', s)
s = re.sub(r'あなたは[^\"]*熱量[^\"]*', 'あなたは商品情報を客観的に紹介する編集者です。体験談・一人称は禁止。', s)
# Strong title/FAQ rules appended to the title instruction line
old = '- title: 25〜40文字。商品名を自然に含め、価格や「レビュー」「口コミ」「おすすめ」「徹底解説」等の定型語は含めない'
new = old + '。一人称（私/僕/我が家）・体験談（変えてから/買ってから/〜した話/取り戻した）・誇張（劇的に/圧倒的/絶望/ガラリ）・クーポン/%/価格は絶対禁止。客観的な独自キャッチコピーにすること'
if old in s and '客観的な独自キャッチコピー' not in s:
    s = s.replace(old, new, 1)
# FAQ/merits exact counts wherever the schema is described
s = s.replace('"faq": [{"q": "質問", "a": "回答"}]', '"faq": [{"q": "具体的な質問1", "a": "回答1"}, {"q": "具体的な質問2", "a": "回答2"}, {"q": "具体的な質問3", "a": "回答3"}]')
if 'FAQは必ず3組' not in s:
    s = s.replace(new, new + '。FAQは必ず3組（q/aとも空欄・汎用・重複禁止）、meritsは必ず3つ', 1) if new in s else s
if s != orig:
    p.write_text(s, encoding='utf-8'); print('PATCHED article_generator.py')
else:
    print('NOCHANGE article_generator.py')
# Rakuten API 429 backoff in rakuten_api.py if present
for path in ('rakuten_api.py',):
    q = pathlib.Path(path)
    if q.exists():
        t = q.read_text(encoding='utf-8')
        if '429' not in t:
            t = t.replace('response = requests.get(', 'response = requests.get(', 1)
            print('rakuten_api 429 check: manual review needed')
print('DONE')
