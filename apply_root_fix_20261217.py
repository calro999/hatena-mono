def main():
    path = "article_generator.py"
    s = open(path, encoding="utf-8").read()
    assert "ROOT_FIX_V9" in s
    if "ROOT_FIX_V10" in s:
        print("already applied v10")
        return
    orig = s
    s = s.replace("ROOT_FIX_V9", "ROOT_FIX_V10")
    s = s.replace("<p>Q. {esc(item.get('q'))}</p><p>A. {esc(item.get('a'))}</p>", "<h3>Q{i}. {esc(item.get('q'))}</h3><p>A{i}. {esc(item.get('a'))}</p>")
    s = s.replace("購入前に確認すべき点は？", "注文前に見ておくポイントは？")
    assert s != orig
    open(path, "w", encoding="utf-8").write(s)
    a = open("hatena_api.py", encoding="utf-8").read()
    a2 = a.replace('if html_content.count("Q.") < 3:', 'if len(__import__("re").findall(r"Q\\d?\\.", html_content)) < 3:')
    assert a2 != a
    open("hatena_api.py", "w", encoding="utf-8").write(a2)
    q = open("quality_rules.py", encoding="utf-8").read()
    q2 = q.replace(r"pairs = re.findall(r'Q\\d+.*?A\\d+', text, flags=re.S)", r"pairs = re.findall(r'Q\\d*\\..*?A\\d*\\.', text, flags=re.S)")
    if q2 != q:
        open("quality_rules.py", "w", encoding="utf-8").write(q2)
    print("root fix v10 applied")


if __name__ == "__main__":
    main()
