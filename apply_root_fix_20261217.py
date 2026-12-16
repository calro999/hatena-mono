def main():
    path = "article_generator.py"
    s = open(path, encoding="utf-8").read()
    assert "ROOT_FIX_V7" in s
    if "ROOT_FIX_V8" in s:
        print("already applied v8")
        return
    orig = s
    s = s.replace("ROOT_FIX_V7", "ROOT_FIX_V8")
    s = s.replace("<h3>Q{i}. {esc(item.get('q'))}</h3><p>A{i}. {esc(item.get('a'))}</p>", "<p>Q. {esc(item.get('q'))}</p><p>A. {esc(item.get('a'))}</p>")
    assert s != orig
    assert "<p>Q. {esc(item.get('q'))}</p>" in s
    open(path, "w", encoding="utf-8").write(s)
    print("root fix v8 applied")


if __name__ == "__main__":
    main()
