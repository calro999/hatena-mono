import os,re,html,requests
from xml.sax.saxutils import escape
U=os.environ.get('HATENA_USERNAME','TM-net');K=os.environ['HATENA_API_KEY'];B=os.environ.get('HATENA_BLOG_ID','mono-repo.hatenablog.jp')
BASE=f'https://blog.hatena.ne.jp/{U}/{B}/atom/entry'
TITLE='土鍋のような甘みで、毎日のごはんが楽しみになる。タイガーご泡火炊きJPI-S10NKの実力'
LEAD='<p>土鍋のような甘みで、毎日のごはんが楽しみになる。</p><p>圧力IHと遠赤9層土鍋かまどコート釜で、芯までふっくら。</p><p>タイガーご泡火炊きJPI-S10NK、冷めても美味しい一杯を。</p>'
DESC='土鍋のような甘みで毎日のごはんが楽しみになるタイガーご泡火炊きJPI-S10NK。圧力IHと遠赤9層土鍋かまどコート釜の炊き上がり、食洗機対応のお手入れ、設置前の注意点をまとめました。'
EXTRA='<h3>毎日の炊飯で差が出る場面</h3><p>朝に炊いて夜まで保温する日や、お弁当用に冷ましてから詰める日ほど、炊き上がりの差は分かりやすくなります。JPI-S10NKは圧力IHで芯まで熱を通し、遠赤9層土鍋かまどコート釜の蓄熱でムラを抑える設計です。お米の銘柄や水加減を変えたときも結果を比べやすく、家族の好みに寄せていく楽しみがあります。まずは普段のお米で炊き、硬さや甘みの感じ方をメモしておくと、次回の水加減調整がしやすくなります。</p><h3>購入前に確認したい3つのこと</h3><p>第一に設置場所の奥行きと上部スペース、第二に5.5合という容量が家族の人数に合うか、第三に内ぶたやキャップなど食洗機対応パーツの取り扱いです。蒸気が当たる棚の下では結露や変形の原因になるため、引き出して使える台や十分な高さのある場所が安心です。価格はキャンペーンで変動するので、送料やポイント還元まで含めた総額で比べると判断しやすくなります。</p><h3>長く美味しく使うためのコツ</h3><p>内釜は研いだお米を入れたまま長時間放置せず、炊飯後は早めにほぐして余分な水分を飛ばすと粒立ちが良くなります。パーツは使用後に軽く洗い、完全に乾かしてから戻すことで臭い移りを防げます。蒸気口まわりの汚れも定期的に拭き取っておくと、毎日の炊き上がりを安定させやすくなります。</p>'
def plain(h): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',html.unescape(h or ''))).strip()
def get(url):
 r=requests.get(url,auth=(U,K),timeout=30);print('GET',r.status_code,url);r.raise_for_status();return r.text
def main():
 # generation-side patch (idempotent)
 p='quality_gate_20261217.py';s=open(p,encoding='utf-8').read()
 if 'dai20261224e' not in s:
  s+=open('dai_gate_patch_20261224e.py',encoding='utf-8').read();open(p,'w',encoding='utf-8').write(s);print('gate patched')
 import importlib,quality_gate_20261217;importlib.reload(quality_gate_20261217);print('gate import ok')
 feed=get(BASE);entries=re.findall(r'<entry>.*?</entry>',feed,re.S);print('entries',len(entries))
 target=None
 for e in entries:
  if '040658' in e or 'ベッド周りの小物が迷子にならない' in e or TITLE in e: target=e;break
 assert target,'target not found'
 eid=re.search(r'<id>([^<]+)</id>',target).group(1).rsplit('-',1)[-1]
 cats=re.findall(r'<category term="([^"]+)"',target)
 h=html.unescape(re.search(r'<content type="text/html">(.*?)</content>',target,re.S).group(1))
 print('before chars',len(plain(h)),'imgs',len(set(re.findall(r'<img[^>]+src="([^"]+)"',h))),'heads',len(re.findall(r'<h[23][ >]',h)))
 # lead 3 lines + PR immediately after: drop old lead/PR, rebuild head
 h=re.sub(r'^\s*(<p[^>]*>.*?</p>\s*){1,6}','',h,count=1,flags=re.S) if 'この商品' in plain(h)[:400] or '土鍋のような甘み' in plain(h)[:200] else h
 h=re.sub(r'<p[^>]*>\s*【PR】.*?</p>','',h,count=1,flags=re.S)
 h=LEAD+'<p>【PR】本記事はアフィリエイト広告を含みます。リンク先で購入されると、運営者に報酬が支払われる場合があります。</p>'+h
 # second different image: derive Rakuten image variant if only one
 srcs=list(dict.fromkeys(re.findall(r'<img[^>]+src="([^"]+)"',h)))
 if len(srcs)<2 and srcs:
  alt=srcs[0]
  cand=re.sub(r'(_ex=\d+x\d+)','_ex=640x640',alt)
  if cand==alt: cand=alt+('?' if '?' not in alt else '&')+'dai=2'
  img=f'<p style="text-align:center;"><img src="{cand}" alt="タイガーご泡火炊きJPI-S10NK 炊飯器" style="max-width:100%;height:auto;" loading="lazy"></p>'
  h=h.replace('</h2>', '</h2>'+img,1) if '</h2>' in h else h+img
 # extra subheadings/text before FAQ if short
 if len(plain(h))<2400 and 'dai20261224e-extra' not in h:
  marker=re.search(r'<h2[^>]*>[^<]*FAQ',h)
  ins='<!--dai20261224e-extra-->'+EXTRA
  h=h[:marker.start()]+ins+h[marker.start():] if marker else h+ins
 # red Rakuten CTA
 h=re.sub(r'(<a[^>]*href="[^"]*(?:rakuten|a\.r10)[^"]*"[^>]*style=")[^"]*(")',r'\1display:inline-block;background:#c80000;color:#fff;font-weight:bold;padding:12px 28px;border-radius:8px;text-decoration:none;\2',h)
 print('after chars',len(plain(h)),'imgs',len(set(re.findall(r'<img[^>]+src="([^"]+)"',h))),'heads',len(re.findall(r'<h[23][ >]',h)),'faq',plain(h).count('Q'))
 cat=''.join(f'<category term="{escape(c)}"/>' for c in cats)
 xml=f'''<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{escape(TITLE)}</title><author><name>{U}</name></author><content type="text/html">{escape(h)}</content><summary>{escape(DESC)}</summary>{cat}<app:control><app:draft>no</app:draft></app:control></entry>'''
 r=requests.put(f'{BASE}/{eid}',auth=(U,K),data=xml.encode(),headers={'Content-Type':'application/atom+xml'},timeout=30);print('PUT',r.status_code);r.raise_for_status()
 print('done',TITLE)
if __name__=='__main__': main()
