import pathlib
pp=pathlib.Path('amazon_hatena_poster.py'); p=pp.read_text()
p=p.replace('if val_errors:','if val_errors and any(str(e).strip() for e in val_errors):')
pp.write_text(p)
print('poster validation fix10')
print('RESULT hatena fix10 ok')






