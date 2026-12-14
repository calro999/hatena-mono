import re
s=open('repair_hatena2.py',encoding='utf-8').read()
subs=[
 (r'\["rakuten"\]\s*\*\s*9','["rakuten"] * 12'),
 (r'for i in range\(12\):','for i in range(15):'),
 (r'need\s*=\s*3\s*-\s*len\(dr\)','need = 5 - len(dr)'),
 (r'len\(dr3\)\s*<\s*3','len(dr3) < 5'),
 (r'ok\s*<\s*3','ok < 5'),
 (r'len\(pub2\)\s*!=\s*12','len(pub2) != 15'),
 (r'ok\s*!=\s*12','ok != 15'),
 (r'len\(pub\)\s*==\s*12','len(pub) == 15'),
 (r'okp\s*==\s*12','okp == 15'),
 (r'len\(dr\)\s*==\s*3','len(dr) == 5'),
 (r'okd\s*==\s*3','okd == 5'),
]
for pat,repl in subs:
    s2=re.sub(pat,repl,s)
    print(pat,'OK' if s2!=s else 'MISS')
    s=s2
open('repair_hatena2.py','w',encoding='utf-8').write(s)
assert 'range(15)' in s
print('FIX19 DONE')
