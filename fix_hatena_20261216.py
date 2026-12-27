import os,re,requests,base64,hashlib,datetime,xml.etree.ElementTree as ET
ID=os.environ['HATENA_ID']; KEY=os.environ['HATENA_API_KEY']; BLOG='mono-repo.hatenablog.jp'
NS={'a':'http://www.w3.org/2005/Atom','app':'http://www.w3.org/2007/app'}
def wsse():
 nonce=os.urandom(16); created=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
 digest=base64.b64encode(hashlib.sha1(nonce+created.encode()+KEY.encode()).digest()).decode()
 return {'X-WSSE':f'UsernameToken Username="{ID}", PasswordDigest="{digest}", Nonce="{base64.b64encode(nonce).decode()}", Created="{created}"','Content-Type':'application/atom+xml'}
TARGETS={'173000','160000','143000','130000','113000','100000','083000','070000'}
url=f'https://blog.hatena.ne.jp/{ID}/{BLOG}/atom/entry'
entries=[]
for page in range(5):
 r=requests.get(url,headers=wsse(),timeout=30); print('feed',r.status_code); root=ET.fromstring(r.content)
 for e in root.findall('a:entry',NS):
  alt=[l.get('href') for l in e.findall('a:link',NS) if l.get('rel')=='alternate']
  if alt and '/2026/12/16/' in alt[0] and alt[0].rstrip('/').split('/')[-1] in TARGETS: entries.append(e)
 nxt=[l.get('href') for l in root.findall('a:link',NS) if l.get('rel')=='next']
 if not nxt: break
 url=nxt[0]
print('targets',len(entries))
ANCH=r'<a\b[^>]*href="[^"]*{kw}[^"]*"[^>]*>.*?</a>'
for e in entries:
 title=e.findtext('a:title',default='',namespaces=NS)
 alt=[l.get('href') for l in e.findall('a:link',NS) if l.get('rel')=='alternate'][0]
 edit=[l.get('href') for l in e.findall('a:link',NS) if l.get('rel')=='edit'][0]
 body=e.findtext('a:content',default='',namespaces=NS)
 rak=re.findall(ANCH.format(kw=r'(?:rakuten|r10\.to)'),body,re.I|re.S)
 ama=re.findall(ANCH.format(kw='amazon'),body,re.I|re.S)
 body=re.sub(ANCH.format(kw='yahoo'),'',body,flags=re.I|re.S)
 body=re.sub(ANCH.format(kw=r'(?:rakuten|r10\.to)'),'',body,flags=re.I|re.S)
 body=re.sub(ANCH.format(kw='amazon'),'',body,flags=re.I|re.S)
 body=re.sub(r'https?://[^\s)]*yahoo[^\s)]*','',body,flags=re.I)
 head='【PR】\n\n'+('\n'.join(rak[:1])+'\n\n' if rak else '')
 tail='\n\n'+ama[0]+'\n' if ama else ''
 new=head+body.strip()+tail
 ET.register_namespace('',NS['a']); ET.register_namespace('app',NS['app'])
 entry=ET.Element('{http://www.w3.org/2005/Atom}entry')
 ET.SubElement(entry,'{http://www.w3.org/2005/Atom}title').text=title
 c=ET.SubElement(entry,'{http://www.w3.org/2005/Atom}content',{'type':'text/x-markdown'}); c.text=new
 for cat in e.findall('a:category',NS): ET.SubElement(entry,'{http://www.w3.org/2005/Atom}category',{'term':cat.get('term')})
 ctrl=ET.SubElement(entry,'{http://www.w3.org/2007/app}control'); ET.SubElement(ctrl,'{http://www.w3.org/2007/app}draft').text='no'
 r=requests.put(edit,headers=wsse(),data=ET.tostring(entry,encoding='utf-8',xml_declaration=True),timeout=30)
 print(alt,'PUT',r.status_code,'rak',len(rak),'ama',len(ama))

# dai title gate all flows 20261227 (comparison etc; reservation/travel excluded)
try:
    import os as _dai_os, sys as _dai_sys
    _dai_sys.path.insert(0, _dai_os.path.dirname(_dai_os.path.abspath(__file__)) or '.')
    _dai_sys.path.insert(0, _dai_os.getcwd())
    import title_seo_20261227 as _dai_ts_all
    _dai_ts_all.install(globals())
except Exception:
    pass
