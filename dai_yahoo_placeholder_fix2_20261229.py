import os,re,requests,xml.etree.ElementTree as ET,xml.sax.saxutils as X
from hatena_api import HatenaAPI
LINKS={'14729835035362599001':'https://yahoo.jp/qxQLzn','14729835035362579616':'https://yahoo.jp/9WuhKN','14729835035362565449':'https://yahoo.jp/RUUWRc','14729835035362554141':'https://yahoo.jp/WyQNok','14729835035362322361':'https://yahoo.jp/7kHUUU'}
p='draft_poster.py';s=open(p).read();print('poster ph',s.count('__YAHOO_AFFILIATE_URL__'));s=s.replace('"__YAHOO_AFFILIATE_URL__"','target_item.get("url","")').replace("'__YAHOO_AFFILIATE_URL__'",'target_item.get("url","")');open(p,'w').write(s)
p='article_formatter.py';s=open(p).read();s2=re.sub(r'yahoo_url\s*=.*placeholder_affiliate_url.*','yahoo_url = placeholder_affiliate_url if str(placeholder_affiliate_url or "").startswith("http") else (item.get("url","") if isinstance(item,dict) else "")',s,count=1);open(p,'w').write(s2);print('formatter fallback',s2!=s)
api=HatenaAPI(os.environ['HATENA_ID'],'mono-repo.hatenablog.jp',os.environ['HATENA_API_KEY'])
BASE='https://blog.hatena.ne.jp/'+os.environ['HATENA_ID']+'/mono-repo.hatenablog.jp/atom'
NS={'atom':'http://www.w3.org/2005/Atom','app':'http://www.w3.org/2007/app'}
def get(eid):
 r=requests.get(BASE+'/entry/'+eid,headers=api._get_wsse_headers(),timeout=30);print('GET',eid,r.status_code);r.raise_for_status();root=ET.fromstring(r.content);return root.findtext('atom:title','',NS),root.findtext('atom:content','',NS),[c.get('term') for c in root.findall('atom:category',NS) if c.get('term')],root.findtext('app:control/app:draft','',NS)
RED='display:inline-block;background:#d32f2f;color:#fff;font-weight:bold;padding:12px 24px;border-radius:6px;text-decoration:none;'
for eid,url in LINKS.items():
 title,body,cats,draft=get(eid);cnt=body.count('__YAHOO_AFFILIATE_URL__');body=body.replace('__YAHOO_AFFILIATE_URL__',url)
 def fix(m):
  tag=m.group(0)
  if url not in tag: return tag
  return re.sub(r'style="[^"]*"','style="'+RED+'"',tag) if 'style=' in tag else tag[:-1]+' style="'+RED+'">'
 body=re.sub(r'<a\b[^>]*>',fix,body);assert '__YAHOO_AFFILIATE_URL__' not in body and url in body
 cat=''.join('<category term="'+X.escape(c,{'"':'&quot;'})+'"/>' for c in cats)
 xml='<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>'+X.escape(title)+'</title><author><name>'+X.escape(os.environ['HATENA_ID'])+'</name></author><content type="text/html">'+X.escape(body)+'</content>'+cat+'<app:control><app:draft>yes</app:draft></app:control></entry>'
 h=api._get_wsse_headers();h['Content-Type']='application/atom+xml; charset=utf-8'
 r=requests.put(BASE+'/entry/'+eid,headers=h,data=xml.encode(),timeout=30);print(eid,title,'replaced',cnt,'PUT',r.status_code);assert r.status_code in (200,201),r.text[:500]
 t2,b2,c2,d2=get(eid);print('verify ph',b2.count('__YAHOO_AFFILIATE_URL__'),'url',b2.count(url),'red',b2.count('#d32f2f'),'draft',d2);assert '__YAHOO_AFFILIATE_URL__' not in b2 and url in b2 and '#d32f2f' in b2
print('ALL_OK')
