import pathlib, re
p = pathlib.Path('repair_hatena2.py')
s = p.read_text(encoding='utf-8')
s2 = re.sub(r'if ok < 12[^:]*:', 'if ok < 12:', s, count=1)
print('final check patched', s2 != s)
p.write_text(s2, encoding='utf-8')
print('fix13 done')







