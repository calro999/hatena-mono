import re, requests
from bs4 import BeautifulSoup
H={'User-Agent':'Mozilla/5.0'}
arc=requests.get('https://mono-repo.hatenablog.jp/archive/2026/12/16',headers=H,timeout=30).text
urls=list(dict.fromkeys(re.findall(r'https://mono-repo\.hatenablog\.jp/entry/2026/12/16/\d+',arc)))
print('count',len(urls))
for u in urls:
 r=requests.get(u,headers=H,timeout=30); s=BeautifulSoup(r.text,'html.parser')
 body=s.select_one('.entry-content') or s
 h=str(body); txt=body.get_text(' ',strip=True)
 def first(p):
  m=re.search(p,h,re.I); return m.start() if m else -1
 rak=first(r'rakuten|a\.r10\.to'); yah=first(r'yahoo|shopping\.yahoo'); ama=len(re.findall(r'amazon',h,re.I))
 q=len(re.findall(r'Q[1-9][.．:]|よくある質問|FAQ',txt)); a=len(re.findall(r'A[1-9][.．:]',txt))
 print(u,'status',r.status_code,'len',len(txt),'rak_first',rak>=0 and (yah<0 or rak<yah),'rak',rak,'yah',yah,'amazon',ama,'Qmark',q,'Amark',a)
