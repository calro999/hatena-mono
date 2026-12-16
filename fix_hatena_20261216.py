import os,re,requests,xml.etree.ElementTree as ET
ID=os.environ['HATENA_ID']; KEY=os.environ['HATENA_API_KEY']; BLOG=os.environ.get('HATENA_BLOG_ID','mono-repo.hatenablog.jp')
NS={'a':'http://www.w3.org/2005/Atom','app':'http://www.w3.org/2007/app'}
TARGETS={'173000','160000','143000','130000','113000','100000','083000','070000'}
url=f'https://blog.hatena.ne.jp/{ID}/{BLOG}/atom/entry'
entries=[]
for page in range(5):
 r=requests.get(url,auth=(ID,KEY),timeout=30); root=ET.fromstring(r.content)
 for e in root.findall('a:entry',NS):
  alt=[l.get('href') for l in e.findall('a:link',NS) if l.get('rel')=='alternate']
  if alt and '/2026/12/16/' in alt[0] and alt[0].rstrip('/').split('/')[-1] in TARGETS: entries.append(e)
 nxt=[l.get('href') for l in root.findall('a:link',NS) if l.get('rel')=='next']
 if not nxt: break
 url=nxt[0]
print('targets found',len(entries))
for e in entries:
 title=e.findtext('a:title',default='',namespaces=NS)
 alt=[l.get('href') for l in e.findall('a:link',NS) if l.get('rel')=='alternate'][0]
 edit=[l.get('href') for l in e.findall('a:link',NS) if l.get('rel')=='edit'][0]
 content=e.findtext('a:content',default='',namespaces=NS)
 lines=content.splitlines()
 rak=[l for l in lines if re.search(r'rakuten|a\.r10\.to',l,re.I)]
 ama=[l for l in lines if 'amazon' in l.lower()]
 keep=[]
 for l in lines:
  if re.search(r'yahoo',l,re.I): continue
  if re.search(r'rakuten|a\.r10\.to',l,re.I): continue
  if 'amazon' in l.lower(): continue
  keep.append(l)
 body='\n'.join(keep).strip()
 head='【PR】\n\n'
 if rak: head+='\n'.join(rak[:2])+'\n\n'
 faq=''
 if len(re.findall(r'Q[1-9][.．:]',body))<3:
  faq=f"\n\n## よくある質問\n\n### Q1. {title[:30]}の価格や在庫はどこで確認できますか？\nA1. 楽天市場の商品ページで、最新の価格・在庫・配送条件をご確認ください。\n\n### Q2. どんな人に向いていますか？\nA2. 本文で紹介した用途や設置場所に当てはまる方に向いています。サイズや仕様が合うか事前にご確認ください。\n\n### Q3. 購入前に注意することはありますか？\nA3. 型番、付属品、保証、返品条件はショップごとに異なるため、注文前に商品ページの表記をご確認ください。\n"
 tail=''
 if ama: tail='\n\n'+ama[0]+'\n'
 new=head+body+faq+tail
 cats=''.join(f'<category term="{c.get(chr(116)+chr(101)+chr(114)+chr(109))}" />' for c in e.findall('a:category',NS))
 xml=f'''<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{title}</title><content type="text/x-markdown">{new}</content>{cats}<app:control><app:draft>no</app:draft></app:control></entry>'''
 # escape content properly via ElementTree rebuild
 entry=ET.Element('{http://www.w3.org/2005/Atom}entry')
 ET.SubElement(entry,'{http://www.w3.org/2005/Atom}title').text=title
 c=ET.SubElement(entry,'{http://www.w3.org/2005/Atom}content',{'type':'text/x-markdown'}); c.text=new
 for cat in e.findall('a:category',NS): ET.SubElement(entry,'{http://www.w3.org/2005/Atom}category',{'term':cat.get('term')})
 ctrl=ET.SubElement(entry,'{http://www.w3.org/2007/app}control'); ET.SubElement(ctrl,'{http://www.w3.org/2007/app}draft').text='no'
 data=ET.tostring(entry,encoding='utf-8',xml_declaration=True)
 r=requests.put(edit,auth=(ID,KEY),data=data,headers={'Content-Type':'application/atom+xml'},timeout=30)
 print(alt,'PUT',r.status_code,'rak_lines',len(rak),'ama_lines',len(ama))
