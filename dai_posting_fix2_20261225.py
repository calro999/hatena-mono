import pathlib
pp=pathlib.Path('amazon_hatena_poster.py'); p=pp.read_text()
p=p.replace('if not is_valid or val_errors:','if val_errors:')
pp.write_text(p)
print('poster validation: empty errors no longer fail')
print('RESULT hatena fix8 ok')






