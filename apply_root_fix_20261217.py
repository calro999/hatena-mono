def main():
    path = "article_generator.py"
    s = open(path, encoding="utf-8").read()
    assert "_root_fix_20261217" in s
    if "add = list(extra)" in s:
        s = s.replace("add = list(extra)", "add = []  # drop duplicate body after summary", 1)
        open(path, "w", encoding="utf-8").write(s)
        print("root fix v2 applied")
    else:
        print("already applied")

if __name__ == "__main__":
    main()
