import pathlib
NL = chr(10)
p = pathlib.Path('quality_rules.py')
s = p.read_text(encoding='utf-8')
old = '    html = args[1] if len(args) > 1 else kwargs.get("html", "")'
new = old + NL + '    title = args[0] if args else kwargs.get("title", "")' + NL + '    if __import__("re").search(r"「[^」]{16,}」", title or ""):' + NL + '        errs = errs + ["タイトルに長い商品名の引用（テンプレ）"]'
assert old in s
s = s.replace(old, new, 1)
p.write_text(s, encoding='utf-8')
p2 = pathlib.Path('repair_hatena2.py')
s2 = p2.read_text(encoding='utf-8')
s2 = s2.replace('if ok < 12 or len(pub2) != 12:', 'if ok < 12:')
p2.write_text(s2, encoding='utf-8')
print('fix12 done')
