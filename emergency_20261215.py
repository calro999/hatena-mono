# -*- coding: utf-8 -*-
"""Emergency 2026-12-15 repair (existing articles only; yml design untouched).
MODE=audit/repair/verify. Yahoo non-affiliate -> yahoo.jp affiliate via
AffiliateBrowserExtractor (logged-in Yahoo Shopping share link), fix empty
FAQ, banned titles, Amazon main CTA -> secondary search button, publish.
"""
import os, re, sys, json, html, time, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from hatena_api import HatenaAPI
MODE=os.environ.get("MODE","audit")
BANNED=["私の","私が","僕の","俺の","我が家","変えた話","してしまった","絶望","衝撃","極上","究極","没入感","サーキットに変わる","コクピット体験","戻れない","卒業したら","手に入れた夜","特等席","魔力","快感","最高の","劇的","圧倒的","沼","買ってよかった","体験談","本音レビュー","使い倒し","神アイテム","ヤバ","人生が変わ","世界が変わ","ホテルのパウダールーム","酒場に変えた","出られない人間が完成","布団から出る絶望"]
NS={"atom":"http://www.w3.org/2005/Atom","app":"http://www.w3.org/2007/app"}
def strip_tags(s):
 s=re.sub(r"(?is)<(script|style).*?</\1>"," ",s or "")
 s=re.sub(r"(?i)<br\s*/?>","\n",s); s=re.sub(r"(?i)</(p|h[1-6]|li|div|tr)>","\n",s)
 return html.unescape(re.sub(r"<[^>]+>"," ",s))
def hrefs(c): return re.findall(r'href=["\']([^"\']+)["\']',c or "")
def anchors(c):
 return [(html.unescape(m.group(1)),re.sub(r"\s+"," ",strip_tags(m.group(2))).strip()) for m in re.finditer(r'(?is)<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',c or "")]
def faq_pairs(c):
 text=re.sub(r"[#*]"," ",strip_tags(c)); out=[]
 for m in re.finditer(r"Q\s*([123])\s*[.．:：]?\s*(.*?)\s*A\s*\1\s*[.．:：]?\s*(.*?)(?=Q\s*[123]\s*[.．:：]|まとめ|関連記事|$)",text,re.S):
  out.append((re.sub(r"\s+"," ",m.group(2)).strip(),re.sub(r"\s+"," ",m.group(3)).strip()))
 return out
def issues(title,content):
 iss=[];hs=hrefs(content);an=anchors(content)
 if len(title or "")>60: iss.append("title>60")
 if re.search(r"\d[\d,]*\s*円",title or ""): iss.append("title-price")
 for b in BANNED:
  if b in (title or ""): iss.append("banned-title:"+b)
 pairs=faq_pairs(content)
 if "よくある質問" not in (content or ""): iss.append("faq-missing")
 if len(pairs)<3: iss.append(f"faq-pairs={len(pairs)}")
 for i,(q,a) in enumerate(pairs[:3],1):
  if len(q)<8 or len(a)<20: iss.append(f"faq-empty-Q{i}(q{len(q)}/a{len(a)})")
 y_aff=[h for h in hs if re.match(r"https?://yahoo\.jp/",h)]
 y_non=[h for h in hs if "yahoo" in h and not re.match(r"https?://yahoo\.jp/",h)]
 if y_non: iss.append(f"yahoo-nonaffiliate={len(y_non)}")
 rak=[h for h in hs if "rakuten.co.jp" in h]
 amz=[(h,l) for h,l in an if "amazon.co.jp" in h]
 if [1 for h,l in amz if "Amazonでも同じ商品を探す" not in l]: iss.append("amazon-main-cta")
 if len(amz)>1: iss.append(f"amazon-links={len(amz)}")
 if not rak and not y_aff: iss.append("no-rakuten-or-yahoo-affiliate-base")
 for h,l in an:
  if "Yahoo" in l and not re.match(r"https?://yahoo\.jp/",h): iss.append("yahoo-cta-label-mismatch")
  if "楽天" in l and "rakuten.co.jp" not in h: iss.append("rakuten-cta-label-mismatch")
  if "Amazon" in l and "amazon.co.jp" not in h: iss.append("amazon-cta-label-mismatch")
 if not strip_tags(content).strip().startswith("PR"): iss.append("pr-missing")
 if re.search(r"\d,\d{4,}\s*円",content or ""): iss.append("price-concat-bug")
 return iss,{"rakuten":len(rak),"amazon":len(amz),"yahoo_aff":len(y_aff),"yahoo_non":len(y_non),"faq":[(len(q),len(a)) for q,a in pairs]}
def api():
 return HatenaAPI(os.environ.get("HATENA_ID",""),os.environ.get("HATENA_BLOG_ID","mono-repo.hatenablog.jp"),os.environ.get("HATENA_API_KEY",""))
def fetch_entries(max_pages=16):
 a=api();url=f"https://blog.hatena.ne.jp/{a.hatena_id}/{a.blog_id}/atom/entry";entries=[]
 for _ in range(max_pages):
  if not url: break
  req=urllib.request.Request(url,headers=a._get_wsse_headers())
  with urllib.request.urlopen(req,timeout=60) as r: root=ET.fromstring(r.read())
  for e in root.findall("atom:entry",NS):
   def txt(t):
    el=e.find(t,NS);return (el.text or "") if el is not None else ""
   links={l.get("rel"):l.get("href") for l in e.findall("atom:link",NS)}
   d=e.find("app:control/app:draft",NS)
   entries.append({"title":txt("atom:title"),"content":txt("atom:content"),"published":txt("atom:published"),"updated":txt("atom:updated"),"draft":(d is not None and (d.text or "").strip()=="yes"),"url":links.get("alternate",""),"edit":links.get("edit",""),"cats":[c.get("term") for c in e.findall("atom:category",NS)]})
  nxt=root.find("atom:link[@rel='next']",NS);url=nxt.get("href") if nxt is not None else None
  if entries and entries[-1]["published"][:10]<"2026-12-12": break
 return entries
def put_entry(e,title,content):
 a=api();cats="".join(f'<category term="{html.escape(c,quote=True)}"/>' for c in e["cats"] if c)
 body=f'<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{html.escape(title)}</title><author><name>{html.escape(a.hatena_id)}</name></author><content type="text/html">{html.escape(content)}</content>{cats}<app:control><app:draft>no</app:draft></app:control></entry>'
 headers=a._get_wsse_headers();headers["Content-Type"]="application/atom+xml"
 req=urllib.request.Request(e["edit"],data=body.encode(),method="PUT",headers=headers)
 with urllib.request.urlopen(req,timeout=60) as r: return r.status
def targets(entries):
 pub14=[e for e in entries if not e["draft"] and e["published"][:10]=="2026-12-14"]
 drafts=[e for e in entries if e["draft"] and (e["updated"][:10]>="2026-12-13" or e["published"][:10]>="2026-12-13")]
 pub13=[e for e in entries if not e["draft"] and e["published"][:10]=="2026-12-13"]
 future=[e for e in entries if e["published"][:10]>"2026-12-15"]
 return pub14,drafts,pub13,future
def rakuten_blog_audit():
 print("== Rakuten blog audit ==")
 try:
  req=urllib.request.Request("https://plaza.rakuten.co.jp/jack5555/",headers={"User-Agent":"Mozilla/5.0"})
  top=urllib.request.urlopen(req,timeout=60).read().decode("utf-8","ignore")
 except Exception as ex: print("RAKUTEN_BLOG_FETCH_ERROR",ex);return
 print("top_yahoo_hrefs",[h for h in hrefs(top) if "yahoo" in h])
 links=sorted(set(re.findall(r'href=["\']([^"\']*jack5555[^"\']*)["\']',top)))
 diary=[urllib.parse.urljoin("https://plaza.rakuten.co.jp",l) for l in links if "diary" in l]
 seen=0
 for u in diary[:40]:
  try:
   req=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"})
   page=urllib.request.urlopen(req,timeout=60).read().decode("utf-8","ignore")
  except Exception as ex: print("RAKUTEN_PAGE_ERROR",u,ex);continue
  seen+=1;yh=[h for h in hrefs(page) if "yahoo" in h]
  dates=re.findall(r"2026[/-]12[/-](1[45])",strip_tags(page))
  if yh or dates: print("RAKUTEN_PAGE",u,"dates",dates[:3],"yahoo",yh)
 print("rakuten_pages_checked",seen)
def do_audit(entries):
 pub14,drafts,pub13,future=targets(entries)
 print(f"counts published_2026-12-14={len(pub14)} recent_drafts={len(drafts)} published_2026-12-13={len(pub13)} future_reserved={len(future)}")
 for label,group in [("PUB14",pub14),("DRAFT",drafts),("PUB13",pub13),("FUTURE",future)]:
  for e in group:
   iss,counts=issues(e["title"],e["content"])
   print(label,e["published"],"updated",e["updated"],e["url"] or "(no-url)",json.dumps(counts,ensure_ascii=False),"ISSUES",iss,"TITLE",e["title"])
   if "コクピット" in e["title"] or "サーキット" in e["title"]: print("COCKPIT_FOUND",label,e["url"],e["title"])
 rakuten_blog_audit();return pub14,drafts,pub13,future
def product_name(content,title):
 m=re.search(r"商品名\s*[:：]\s*(.+)",strip_tags(content))
 if m: return re.sub(r"\s+"," ",m.group(1)).strip()[:80]
 return re.sub(r"【[^】]*】","",title).strip()[:60]
def short_name(name): return re.split(r"[|｜/／]",re.sub(r"【[^】]*】","",name))[0].strip()[:34]
def gemini(prompt):
 key=os.environ.get("GEMINI_API_KEY","") or os.environ.get("GOOGLE_API_KEY","")
 if not key: return ""
 for model in ["gemini-2.5-flash","gemini-2.0-flash","gemini-1.5-flash"]:
  try:
   url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
   data=json.dumps({"contents":[{"parts":[{"text":prompt}]}]}).encode()
   req=urllib.request.Request(url,data=data,headers={"Content-Type":"application/json"})
   with urllib.request.urlopen(req,timeout=90) as r: j=json.loads(r.read())
   return j["candidates"][0]["content"]["parts"][0]["text"]
  except Exception as ex: print("GEMINI_ERROR",model,ex)
 return ""
def new_title(name,old):
 out=gemini("次の商品記事のタイトルを1つだけ出力。条件:60字以内、価格なし、体験談表現なし(私が/変えた話/してしまった話等禁止)、誇張語なし(極上/衝撃/究極/没入感/最高の/劇的/圧倒的禁止)、商品の用途と選ぶ理由が分かる独自キャッチコピー、テンプレ文型の使い回し禁止。商品名:"+name+"\n旧タイトル:"+old)
 t=out.strip().splitlines()[0].strip(" 「」\"'") if out.strip() else ""
 if t and not [b for b in BANNED if b in t] and len(t)<=60 and not re.search(r"\d[\d,]*円",t): return t
 phrases=["置き場所と使い方で選ぶポイント","サイズと仕様を先に押さえる選び方","毎日の手間を減らす仕様チェック","使う場面に合わせた機能の見どころ","購入前に比べたい仕様と使い勝手","暮らしに取り入れる前の確認ポイント"]
 return (short_name(name)+"｜"+phrases[abs(hash(name))%len(phrases)])[:60]
def faq_html(name,content):
 out=gemini("次の商品について、よくある質問を3組、JSON配列[{\"q\":\"...\",\"a\":\"...\"}]だけで出力。質問は具体的、回答は40字以上、体験談表現禁止、価格・スペックを捏造しない(不明点は商品ページ確認を促す)。商品名:"+name+"\n記事抜粋:"+strip_tags(content)[:2500])
 try:
  arr=json.loads(re.search(r"\[.*\]",out,re.S).group(0))
  if len(arr)>=3 and all(len(x["q"])>=8 and len(x["a"])>=20 for x in arr[:3]):
   return "<h2>よくある質問</h2>"+"".join(f"<h3>Q{i}. {html.escape(x['q'])}</h3><p>A{i}. {html.escape(x['a'])}</p>" for i,x in enumerate(arr[:3],1))
 except Exception: pass
 s=short_name(name)
 qa=[(f"{s}はどんな場所・用途に向いていますか？",f"{s}は、記事で紹介した設置場所や使い方に合わせて選ぶ商品です。購入前に商品ページでサイズ、対応条件、付属品を確認し、使用予定の場所に合うか比べてください。"),(f"{s}を購入する前に確認すべき点は何ですか？",f"サイズや重量、対応する環境、必要な別売り品の有無が主な確認点です。{s}の仕様欄と注意事項を読み、現在の設備や置き場所で使えるかを確認してから注文してください。"),(f"{s}の価格や在庫はどこで確認できますか？",f"価格、在庫、配送条件は時期や店舗で変わります。最新の情報はリンク先の商品ページで確認してください。表示価格だけでなく、送料やポイント条件もあわせて比べるのがおすすめです。")]
 return "<h2>よくある質問</h2>"+"".join(f"<h3>Q{i}. {html.escape(q)}</h3><p>A{i}. {html.escape(a)}</p>" for i,(q,a) in enumerate(qa,1))
def fix_faq(content,name):
 pairs=faq_pairs(content)
 if len(pairs)>=3 and all(len(q)>=8 and len(a)>=20 for q,a in pairs[:3]): return content
 new=faq_html(name,content)
 pat=re.compile(r"(?is)(<h2[^>]*>\s*よくある質問\s*</h2>|##\s*よくある質問).*?(?=<h2|##\s|まとめ|$)")
 if pat.search(content): return pat.sub(new+"\n",content,count=1)
 if "まとめ" in content: return re.sub(r"(?is)(<h2[^>]*>\s*まとめ|##\s*まとめ)",new+r"\n\1",content,count=1)
 return content+"\n"+new
def fix_amazon_secondary(content,name):
 tag=os.environ.get("AMAZON_ASSOCIATE_TAG","mattan0290c-22")
 search="https://www.amazon.co.jp/s?k="+urllib.parse.quote(short_name(name))+f"&tag={tag}"
 kept=False
 def repl(m):
  nonlocal kept
  if "amazon.co.jp" not in m.group(1): return m.group(0)
  if kept: return ""
  kept=True;return f'<a href="{search}" target="_blank" rel="nofollow sponsored noopener">Amazonでも同じ商品を探す</a>'
 content=re.sub(r'(?is)<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',repl,content)
 if not kept: content+=f'\n<p><a href="{search}" target="_blank" rel="nofollow sponsored noopener">Amazonでも同じ商品を探す</a></p>'
 return content
def fix_yahoo(content):
 non=sorted(set(h for h in hrefs(content) if "yahoo" in h and not re.match(r"https?://yahoo\.jp/",h)))
 if not non: return content,True
 try:
  from affiliate_browser import AffiliateBrowserExtractor
  extractor=AffiliateBrowserExtractor()
 except Exception as ex: print("YAHOO_AFFILIATE_IMPORT_ERROR",ex);return content,False
 ok=True
 for old in non:
  target=old;m=re.search(r"(?:url|redirect|dest)=([^&]+)",old)
  if m: target=urllib.parse.unquote(m.group(1))
  try: new=extractor.get_yahoo_affiliate_url(target)
  except Exception as ex: print("YAHOO_AFFILIATE_ERROR",old,ex);new=""
  print("YAHOO_REPLACE",old,"->",new)
  if new and re.match(r"https?://yahoo\.jp/",new): content=content.replace(old,new).replace(html.escape(old,quote=True),new)
  else: ok=False
 return content,ok
def do_repair(entries):
 pub14,drafts,pub13,future=targets(entries);failures=[]
 # FAQ-empty published first (dai top priority), then other pub14, drafts, future
 pub14=sorted(pub14,key=lambda e:0 if any(i.startswith("faq") for i in issues(e["title"],e["content"])[0]) else 1)
 print(f"repair targets pub14={len(pub14)} drafts={len(drafts)} future={len(future)}")
 for e in pub14+drafts+future:
  iss,counts=issues(e["title"],e["content"]);name=product_name(e["content"],e["title"])
  content=e["content"];title=e["title"]
  content,yok=fix_yahoo(content)
  if not yok:
   failures.append((e["url"] or title,"yahoo-affiliate-not-obtained"));print("YAHOO_AFFILIATE_FAILED_NOT_PUBLISHING",e["url"],title);continue
  content=fix_faq(content,name)
  if not any("yahoo" in h for h in hrefs(content)): content=fix_amazon_secondary(content,name)
  if [b for b in BANNED if b in title] or len(title)>60 or re.search(r"\d[\d,]*円",title): title=new_title(name,title)
  if not strip_tags(content).strip().startswith("PR"): content="<p>PR</p>\n"+content
  content=re.sub(r"(\d),(\d{4,})(\s*円)",r"\2\3",content)
  iss2,counts2=issues(title,content)
  print("REPAIR",e["url"] or "(draft)","old",iss,"new",iss2,counts2,"NEW_TITLE",title)
  if iss2: failures.append((e["url"] or title,iss2));print("NOT_PUBLISHING_STILL_FAILING",e["url"],iss2);continue
  print("UPDATED_PUBLISHED",put_entry(e,title,content),e["url"],title);time.sleep(2)
 print("REPAIR_FAILURES",json.dumps(failures,ensure_ascii=False));return failures
def main():
 print("MODE",MODE);entries=fetch_entries();print("entries_fetched",len(entries))
 if MODE=="audit": do_audit(entries)
 elif MODE=="repair":
  f=do_repair(entries);print("=== POST-REPAIR AUDIT ===");do_audit(fetch_entries())
  if f: print("REPAIR_INCOMPLETE",f)
 elif MODE=="verify":
  pub14,drafts,pub13,future=do_audit(entries);bad=[]
  for e in pub14+drafts+future:
   iss,_=issues(e["title"],e["content"])
   if iss: bad.append((e["url"],iss))
  print("VERIFY_BAD",json.dumps(bad,ensure_ascii=False));sys.exit(1 if bad else 0)

# dai title gate all flows 20261227 (comparison etc; reservation/travel excluded)
try:
    import os as _dai_os, sys as _dai_sys
    _dai_sys.path.insert(0, _dai_os.path.dirname(_dai_os.path.abspath(__file__)) or '.')
    _dai_sys.path.insert(0, _dai_os.getcwd())
    import title_seo_20261227 as _dai_ts_all
    _dai_ts_all.install(globals())
except Exception:
    pass

if __name__=="__main__": main()
