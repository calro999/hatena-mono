import os,re,html,requests,hashlib,urllib.parse
from xml.sax.saxutils import escape
U=os.environ.get('HATENA_USERNAME') or 'TM-net';K=os.environ['HATENA_API_KEY'];B=os.environ.get('HATENA_BLOG_ID') or 'mono-repo.hatenablog.jp'
BASE=f'https://blog.hatena.ne.jp/{U}/{B}/atom/entry'
TITLE='土鍋のような甘みで、毎日のごはんが楽しみになる。タイガーご泡火炊きJPI-S10NKの実力'
LEAD='<p>土鍋のような甘みで、毎日のごはんが楽しみになる。</p><p>圧力IHと遠赤9層土鍋かまどコート釜で、芯までふっくら。</p><p>タイガーご泡火炊きJPI-S10NK、冷めても美味しい一杯を。</p>'
DESC='土鍋のような甘みで毎日のごはんが楽しみになるタイガーご泡火炊きJPI-S10NK。圧力IHと遠赤9層土鍋かまどコート釜の炊き上がり、食洗機対応のお手入れ、設置前の注意点をまとめました。'
EXTRA='<h3>毎日の炊飯で差が出る場面</h3><p>朝に炊いて夜まで保温する日や、お弁当用に冷ましてから詰める日ほど、炊き上がりの差は分かりやすくなります。JPI-S10NKは圧力IHで芯まで熱を通し、遠赤9層土鍋かまどコート釜の蓄熱でムラを抑える設計です。お米の銘柄や水加減を変えたときも結果を比べやすく、家族の好みに寄せていく楽しみがあります。まずは普段のお米で炊き、硬さや甘みの感じ方をメモしておくと、次回の水加減調整がしやすくなります。</p><h3>購入前に確認したい3つのこと</h3><p>第一に設置場所の奥行きと上部スペース、第二に5.5合という容量が家族の人数に合うか、第三に内ぶたやキャップなど食洗機対応パーツの取り扱いです。蒸気が当たる棚の下では結露や変形の原因になるため、引き出して使える台や十分な高さのある場所が安心です。価格はキャンペーンで変動するので、送料やポイント還元まで含めた総額で比べると判断しやすくなります。</p><h3>長く美味しく使うためのコツ</h3><p>内釜は研いだお米を入れたまま長時間放置せず、炊飯後は早めにほぐして余分な水分を飛ばすと粒立ちが良くなります。パーツは使用後に軽く洗い、完全に乾かしてから戻すことで臭い移りを防げます。蒸気口まわりの汚れも定期的に拭き取っておくと、毎日の炊き上がりを安定させやすくなります。</p>'
def cdn(u): return 'https://cdn.image.st-hatena.com/image/scale/'+hashlib.sha1(u.encode()).hexdigest()+'/backend=imagemagick;height=400;version=1;width=400/'+urllib.parse.quote(u,safe='')
RAW=['https://thumbnail.image.rakuten.co.jp/@0_mall/tiger/cabinet/1029/jpi_s10nk_1.jpg','https://thumbnail.image.rakuten.co.jp/@0_mall/auc-trendone/cabinet/104/jpi-s10nk-1.jpg']
IMGS=[cdn(u) for u in RAW]
def plain(h): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',html.unescape(h or ''))).strip()
def get(url):
 r=requests.get(url,auth=(U,K),timeout=30);print('GET',r.status_code,url);r.raise_for_status();return r.text
def main():
 import quality_gate_20261217;print('gate import ok',IMGS)
 target=None;url=BASE
 for page in range(10):
  feed=get(url);entries=re.findall(r'<entry>.*?</entry>',feed,re.S);print('page',page,'entries',len(entries))
  for e in entries:
   if '040658' in e or 'ベッド周りの小物が迷子にならない' in e or TITLE in e: target=e;break
  if target: break
  m=re.search(r'<link rel="next" href="([^"]+)"',feed)
  if not m: break
  url=html.unescape(m.group(1))
 assert target,'target not found'
 eid=re.search(r'<id>([^<]+)</id>',target).group(1).rsplit('-',1)[-1]
 cats=re.findall(r'<category term="([^"]+)"',target)
 h=html.unescape(re.search(r'<content type="text/html">(.*?)</content>',target,re.S).group(1))
 h=re.sub(r'https://thumbnail\.image\.rakuten\.co\.jp/@0_mall/tiger/cabinet/1029/jpi_s10nk_1\.jpg[^" ]*',IMGS[0],h)
 h=re.sub(r'https://thumbnail\.image\.rakuten\.co\.jp/@0_mall/auc-trendone/cabinet/104/jpi-s10nk-1\.jpg[^" ]*',IMGS[1],h)
 print('before chars',len(plain(h)),'imgs',len(set(re.findall(r'<img[^>]+src="([^"]+)"',h))),'heads',len(re.findall(r'<h[23][ >]',h)))
 if 'この商品' in plain(h)[:400] or '土鍋のような甘み' in plain(h)[:200]: h=re.sub(r'^\s*(<p[^>]*>.*?</p>\s*){1,6}','',h,count=1,flags=re.S)
 h=re.sub(r'<p[^>]*>\s*【PR】.*?</p>','',h,count=1,flags=re.S)
 price='<p><strong>価格：36,080円</strong>（税込・送料無料）</p>' if '36,080円' not in h else ''
 h=LEAD+'<p>【PR】本記事はアフィリエイト広告を含みます。リンク先で購入されると、運営者に報酬が支払われる場合があります。</p>'+price+h
 srcs=set(re.findall(r'<img[^>]+src="([^"]+)"',h))
 for i,u in enumerate(IMGS):
  if u not in srcs and len(srcs)<2:
   img=f'<p style="text-align:center;"><img src="{u}" alt="タイガーご泡火炊きJPI-S10NK 炊飯器{i+1}" style="max-width:100%;height:auto;" loading="lazy"></p>'
   if i==0 and '</h2>' in h: h=h.replace('</h2>','</h2>'+img,1)
   else:
    m=re.search(r'<h2[^>]*>[^<]*FAQ',h);h=h[:m.start()]+img+h[m.start():] if m else h+img
   srcs.add(u)
 if 'dai20261224e-extra' not in h:
  marker=re.search(r'<h2[^>]*>[^<]*FAQ',h);ins='<!--dai20261224e-extra-->'+EXTRA
  h=h[:marker.start()]+ins+h[marker.start():] if marker else h+ins
 h=re.sub(r'(<a[^>]*href="[^"]*(?:rakuten|a\.r10)[^"]*"[^>]*style=")[^"]*(")',r'\1display:inline-block;background:#c80000;color:#fff;font-weight:bold;padding:12px 28px;border-radius:8px;text-decoration:none;\2',h)
 print('after chars',len(plain(h)),'imgs',len(set(re.findall(r'<img[^>]+src="([^"]+)"',h))),'heads',len(re.findall(r'<h[23][ >]',h)))
 cat=''.join(f'<category term="{escape(c)}"/>' for c in cats)
 xml=f'''<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{escape(TITLE)}</title><author><name>{U}</name></author><content type="text/html">{escape(h)}</content><summary>{escape(DESC)}</summary>{cat}<app:control><app:draft>no</app:draft></app:control></entry>'''
 r=requests.put(f'{BASE}/{eid}',auth=(U,K),data=xml.encode(),headers={'Content-Type':'application/atom+xml'},timeout=30);print('PUT',r.status_code);r.raise_for_status()
 print('done',TITLE)
if __name__=='__main__': main()
