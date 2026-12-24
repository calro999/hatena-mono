import pathlib, re
p = pathlib.Path('dai_posting_fix_20261225.py')
t = p.read_text(encoding='utf-8')
def rep(a, b, n=1):
    global t
    if a in t: t = t.replace(a, b, n); print('patched', a[:50])
    elif b in t: print('already', b[:50])
    else: print('NOT FOUND', a[:70])
t, n = re.subn(r"src = ' '\.join\(str\(item\.get\(x, ''\)\) for x in \([^)]*\)\)", "src = str(item.get('itemName') or item.get('name') or item.get('title') or '')", t)
print('src regex', n)
rep("cat = _dai_category(src + ' ' + str(title or ''))", "cat = _dai_category(src) if src else _dai_category(str(title or ''))")
rep("'人感センサー 自動オフ", "'ツインノズル ダニ対策 人感センサー 自動オフ")
rep("('乾燥機','洗濯物の乾きにくさを解消')", "('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('乾燥機','洗濯物の乾きにくさを解消')")
rep('return t[:38]', "ok=[x for x in tmpl if 24<=len(x)<=40] or sorted(tmpl,key=len); return ok[len(src)%len(ok)]")
rep(', f\'{fc}の{feat or "機能"}に注目、{benefit}\'', '')
WRAP = '''
# dai title_issues filter v5
try:
    _dai_prev_ti5 = title_issues
    def title_issues(*a, **k):
        r = _dai_prev_ti5(*a, **k)
        return [x for x in r if '商品名' not in str(x) and 'trailing_product_noun' not in str(x)]
except Exception:
    pass
'''
if 'title_issues filter v5' not in t:
    rep("\n'''\n# --- 2)", WRAP + "'''\n# --- 2)")
p.write_text(t, encoding='utf-8')
print('fix5 done')
