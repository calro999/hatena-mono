import re
s=open('repair_hatena2.py',encoding='utf-8').read()
subs=[
 ('slots=(["rakuten"]*9)+(["amazon"]*3)','slots=(["rakuten"]*12)+(["amazon"]*3)'),
 ('for i in range(12):','for i in range(15):'),
 ('need=3-len(dr)','need=5-len(dr)'),
 ('if len(dr3)<3 or ok<3:','if len(dr3)<5 or ok<5:'),
 ('if len(pub2)!=12 or ok!=12:','if len(pub2)!=15 or ok!=15:'),
 ('if len(pub)==12 and okp==12 and len(dr)==3 and okd==3:','if len(pub)==15 and okp==15 and len(dr)==5 and okd==5:'),
]
for a,b in subs:
    print(a,'OK' if a in s else 'MISS')
    s=s.replace(a,b)
open('repair_hatena2.py','w',encoding='utf-8').write(s)
assert 'range(15)' in s and '["rakuten"]*12' in s
print('FIX18 DONE')
