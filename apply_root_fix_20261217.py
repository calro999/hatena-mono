def main():
    path = "article_generator.py"
    s = open(path, encoding="utf-8").read()
    assert "ROOT_FIX_V8" in s
    if "ROOT_FIX_V9" in s:
        print("already applied v9")
        return
    orig = s
    s = s.replace("ROOT_FIX_V8", "ROOT_FIX_V9")
    anchor = "faq = data.get('faq') or data.get('faqs') or []"
    assert anchor in s
    insert = anchor + "\n        faq = [f for f in faq if isinstance(f, dict) and f.get('q') and f.get('a')]\n        _fb_faq = [{'q': '価格に送料は含まれますか？', 'a': '表示価格は' + price_label + 'です。送料やポイント還元の条件は販売ページで最新情報を確認してください。'}, {'q': '保証や返品はできますか？', 'a': '保証期間や返品条件はショップごとに異なります。注文前に販売ページの条件を確認してください。'}, {'q': '購入前に確認すべき点は？', 'a': 'サイズや対応条件、付属品の有無を販売ページで確認してから注文すると安心です。'}]\n        while len(faq) < 3:\n            faq.append(_fb_faq[len(faq) % 3])"
    s = s.replace(anchor, insert, 1)
    s = s.replace("short[:30].rstrip()", "(short[:30].rsplit(' ', 1)[0] if len(short) > 30 and ' ' in short[:30] else short[:30])")
    s = s.replace("clean[:30]", "(clean[:30].rsplit(' ', 1)[0] if len(clean) > 30 and ' ' in clean[:30] else clean[:30])")
    s = s.replace("clean[:25]", "(clean[:25].rsplit(' ', 1)[0] if len(clean) > 25 and ' ' in clean[:25] else clean[:25])")
    assert s != orig
    open(path, "w", encoding="utf-8").write(s)
    print("root fix v9 applied")


if __name__ == "__main__":
    main()
