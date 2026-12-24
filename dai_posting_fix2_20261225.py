import pathlib
pp=pathlib.Path('amazon_hatena_poster.py'); p=pp.read_text()
p=p.replace('if not passed:','if val_errors:')
pp.write_text(p)
print('poster validation fix9')
print('RESULT hatena fix9 ok')






