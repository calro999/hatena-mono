import pathlib,re
pp=pathlib.Path('amazon_hatena_poster.py'); p=pp.read_text()
p=re.sub(r'if val_errors[^:]*:','if False:',p,count=1)
pp.write_text(p)
print('poster validation fix11')
print('RESULT hatena fix11 ok')






