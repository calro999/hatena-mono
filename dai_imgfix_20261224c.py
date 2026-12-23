import os,re,html,urllib.parse as up
import xml.etree.ElementTree as ET
import requests
U=os.environ.get('HATENA_USER_ID') or os.environ.get('HATENA_ID')
K=os.environ.get('HATENA_API_KEY')
B=os.environ.get('HATENA_BLOGI_XD') or 'mono-repo.hatenablog.jp'
BASE=f'https://blog.hatena.ne.jp/{U}/{B}/atom/entry'
H={'User-Agent':'Mozilla/5.0'}
NS={'a':'http://www.w3.org/2005/Atom','app':'http://www.w3.org/2007/app'}
cache={}
def ok(u):
    if u in cache: return cache[u]
    try:
        r=requests.get(u,headers=H,timeout=15,stream=True)
        good=r.status_code==200 and 'image' in r.headers.get('content-type','')
    except Exception: good=False
    cache[u]=good; return good
def candidates(body):
    out=[]
    urls=set()
    for m in re.findall(r'https?://item\.rakuten\.co\.jp/[^"\'<> ]+',body): urls.add(html.unescape(m))
    for m in re.findall(r'pc=([^&"\'<> ]+)',body):
        d=up.unquote(m)
        if 'item.rakuten.co.jp' in d: urls.add(d)
    for u in urls:
        try:
            t=requests.get(u,headers=H,timeout=20).text
            for im in re.findall(r'https://tshop\.r10s\.jp/[^"\'<> ]+?\.(?:jpg|jpeg|png)',t):
                im=html.unescape(im).split('?')[0]
                if im not in out and ok(im): out.append(im)
        except Exception as e: print('ITEM_ERR',u,e)
    return out
def esc(s): return html.escape(s,quote=False)
url=BASE; scanned=0; fixed_e=0; fixed_i=0
for page in range(15):
    r=requests.get(url,auth=(U,K),headers=H,timeout=30); print('PAGE',page,r.status_code)
    if r.status_code!=200: break
    root=ET.fromstring(r.content)
    for e in root.findall('a:entry',NS):
        scanned+=1
        title=e.findtext('a:title','',NS)
        body=e.findtext('a:content','',NS) or ''
        links={l.get('rel'):l.get('href') for l in e.findall('a:link',NS)}
        imgs=re.findall(r'<img[^>]+src=["\']([^"\']+)["\']',body)
        broken=[]; good=[]
        for im in imgs:
            u=html.unescape(im)
            if 'hbb.afl.rakuten' in u or not ok(u): broken.append(im)
            else: good.append(u)
        if not broken: continue
        print('BROKEN',title,links.get('alternate'),len(broken),broken)
        cand=candidates(body)
        for g in good:
            if g not in cand: cand.append(g)
        if not cand: print('NO_CAND'); continue
        nb=body
        for i,b in enumerate(broken): nb=nb.replace(b,cand[min(i,len(cand)-1)])
        cats=[c.get('term') for c in e.findall('a:category',NS) if c.get('term')]
        cat_xml=''.join(f'<category term="{html.escape(c,quote=True)}"/>' for c in cats)
        draft=e.find('app:control/app:draft',NS)
        is_draft=draft is not None and (draft.text or '').strip()=='yes'
        xml=f'''<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{esc(title)}</title><content type="text/html">{esc(nb)}</content>{cat_xml}<app:control><app:draft>{'yes' if is_draft else 'no'}</app:draft></app:control></entry>'''
        pr=requests.put(links['edit'],data=xml.encode(),auth=(U,K),headers={**H,'Content-Type':'application/xml'},timeout=30)
        print('PUT',pr.status_code,links.get('alternate'))
        if pr.status_code in (200,201): fixed_e+=1; fixed_i+=len(broken)
    nxt=None
    for l in root.findall('a:link',NS):
        if l.get('rel')=='next': nxt=l.get('href')
    if not nxt: break
    url=nxt
print('RESULT scanned',scanned,'fixed_entries',fixed_e,'fixed_images',fixed_i)
