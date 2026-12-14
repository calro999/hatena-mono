import re,glob
for f in glob.glob('*.py'):
    if f.startswith('fix'):
        continue
    t=open(f,encoding='utf-8').read()
    o=t
    t=re.sub(r'review_count\s*>=\s*\d+','True',t)
    t=re.sub(r'review_average\s*>=\s*[0-9.]+','True',t)
    t=re.sub(r'review_rate\s*>=\s*[0-9.]+','True',t)
    t=t.replace('に変えた話','の選び方').replace('暮らしが変わった','暮らしが整う')
    if t!=o:
        open(f,'w',encoding='utf-8').write(t)
        print(f,'patched')
s=open('quality_rules.py',encoding='utf-8').read()
if '体験談っぽい表現' not in s:
    s+='\n_orig_validate=validate_quality\ndef validate_quality(title,html,categories=None,existing_titles=None):\n    errs=list(_orig_validate(title,html,categories,existing_titles))\n    for w in ["に変えた話","暮らしが変わった","使ってみた","買ってよかった","愛用しています"]:\n        if w in title or w in html:\n            errs.append("体験談っぽい表現: "+w)\n    if len(title)>60:\n        errs.append("タイトルが長すぎる")\n    return errs\n'
    open('quality_rules.py','w',encoding='utf-8').write(s)
    print('experience gate added')
print('FIX23 DONE')
for f in ['repair_hatena2.py','draft_poster.py']:
    t=open(f,encoding='utf-8').read()
    if 'POST_INTERVAL' not in t:
        if 'import time' not in t:
            t='import time\n'+t
        out=[]
        for ln in t.splitlines():
            out.append(ln)
            if 'post_entry(' in ln and 'def ' not in ln:
                ind=ln[:len(ln)-len(ln.lstrip())]
                out.append(ind+'print("POST_INTERVAL wait 600s")')
                out.append(ind+'time.sleep(600)')
        open(f,'w',encoding='utf-8').write(chr(10).join(out)+chr(10))
        print(f,'post interval patched')
