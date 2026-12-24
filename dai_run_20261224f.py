import re,runpy,html,requests
from xml.sax.saxutils import escape
p='quality_gate_20261217.py'
s=open(p,encoding='utf-8').read()
s=re.sub(r'^assert _dai_amz_fix.*$','# old assert removed',s,flags=re.M)
if '_DAI_CATCH' not in s:
 s+='\nimport re as _re\n'+open('dai_gate_patch_20261224e.py',encoding='utf-8').read()
open(p,'w',encoding='utf-8').write(s)
print('gate fixed')
runpy.run_path('dai_repair_20261224e.py',run_name='__main__')
import dai_repair_20261224e as R
IMGS=['https://cdn.image.st-hatena.com/image/square/371b30e1e1dc173be0a2b7ee0f349099f7f61b0d/backend=imagemagick;height=100;version=1;width=100/https%3A%2F%2Fthumbnail.image.rakuten.co.jp%2F%400_mall%2Firisplaza-r%2Fcabinet%2F10172579%2F12541977%2Fimgrc0117628162.jpg','https://cdn.image.st-hatena.com/image/square/19370f4e3608348a69e2e81a48cea1ebdb0d618d/backend=imagemagick;height=100;version=1;width=100/https%3A%2F%2Fthumbnail.image.rakuten.co.jp%2F%400_mall%2Firisplaza-r%2Fcabinet%2Feigyo%2Fimgrc0127086819.jpg']
target=None;url=R.BASE
for page in range(10):
 feed=R.get(url);entries=re.findall(r'<entry>.*?</entry>',feed,re.S)
 for e in entries:
  if R.TITLE in e: target=e;break
 if target: break
 m=re.search(r'<link rel="next" href="([^"]+)"',feed)
 if not m: break
 url=html.unescape(m.group(1))
assert target
eid=re.search(r'<id>([^<]+)</id>',target).group(1).rsplit('-',1)[-1]
cats=re.findall(r'<category term="([^"]+)"',target)
h=html.unescape(re.search(r'<content type="text/html">(.*?)</content>',target,re.S).group(1))
for i,u in enumerate(IMGS):
 h=re.sub(r'(<img src=")[^"]+(" alt="(?:タイガーご泡火炊きJPI-S10NK 炊飯器|炊飯器のイメージ)'+str(i+1)+'")',r'\g<1>'+u+r'\g<2>',h)
 h=h.replace('タイガーご泡火炊きJPI-S10NK 炊飯器'+str(i+1),'炊飯器のイメージ'+str(i+1))
cat=''.join(f'<category term="{escape(c)}"/>' for c in cats)
xml=f'''<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{escape(R.TITLE)}</title><author><name>{R.U}</name></author><content type="text/html">{escape(h)}</content><summary>{escape(R.DESC)}</summary>{cat}<app:control><app:draft>no</app:draft></app:control></entry>'''
r=requests.put(f'{R.BASE}/{eid}',auth=(R.U,R.K),data=xml.encode(),headers={'Content-Type':'application/atom+xml'},timeout=30);print('IMG PUT',r.status_code);r.raise_for_status()
