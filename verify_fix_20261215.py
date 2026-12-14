# -*- coding: utf-8 -*-
import pathlib, re
ROOT=pathlib.Path('.')
changed=[]
def read(p):
 return (ROOT/p).read_text(encoding='utf-8') if (ROOT/p).exists() else ''
def write(p,s):
 if read(p)!=s:
  (ROOT/p).write_text(s,encoding='utf-8');changed.append(p);print('PATCHED',p)
def sub(p,pat,repl,flags=0,count=0):
 s=read(p);n=re.sub(pat,repl,s,flags=flags,count=count)
 if n==s: print('WARN no-match',p,pat[:70])
 write(p,n)
for p in ['amazon_hatena_poster.py','article_generator.py','draft_poster.py','rakuten_api.py']:
 for i,line in enumerate(read(p).splitlines(),1):
  if re.search(r'review_count\s*<|review_average\s*<|item\.get\(.itemCaption|_mock_items|generate_eyecatch|uploaded_image|time\.sleep\(600\)',line):
   print('DIAG',p,i,line.strip()[:160])
STRONG=open('strong_gate.py',encoding='utf-8').read() if pathlib.Path('strong_gate.py').exists() else ''
print('gate placeholder',bool(STRONG))
STRONG=r'''
# === dai確定ルール品質ゲート (2026-12-15) ===
import re as _re
_BANNED_TITLE=["使い心地","選び方","使ってみ","試してみ","実際に使","購入し","買ってみ","我が家","体験","レビュー","検証","チェックした","分かった","実感","おすすめ","徹底解説","完全ガイド","ランキング","掘り下げ","買いなのか","実力を確か","気になる","必見","人気アイテム","話題の","最新モデル","2026年","今年の","の魅力","まとめ"]
_GENERIC_FAQ=["購入前に確認すべき","配送や返品","公式ページでご確認","仕様や付属品は","在庫や価格は変動","一般的な注意点","販売ページでご確認","メーカー保証","返品・交換の条件","送料や配送"]
_PLACEHOLDER=["{{","}}","TODO","XXX","○○","□□","ここに","プレースホルダ","ダミー","example.com","価格未定","__YAHOO","__AFFILIATE","None円","nan円"]
_BRANDS=["sony","panasonic","sharp","toshiba","hitachi","mitsubishi","daikin","apple","samsung","dyson","irobot","shark","象印","タイガー","日立","東芝","シャープ","パナソニック","ソニー","三菱","ダイキン","ダイソン","アイリスオーヤマ","山善","ニトリ","無印良品","anker","logicool","ロジクール","バッファロー","エレコム"]
def _strip(h):
 return _re.sub(r"<[^>]+>"," ",h or "")
def validate_quality(title,html,categories=None,existing_titles=None,expected_price=None,expected_image=None,mode="public",**kw):
 errors=[]
 try: errors+=list(_validate_quality_legacy(title,html,categories,existing_titles) or [])
 except TypeError:
  try: errors+=list(_validate_quality_legacy(title,html) or [])
  except Exception: pass
 except Exception: pass
 t=(title or "").strip();h=html or "";text=_strip(h)
 if not t: errors.append("title empty")
 if _re.search(r"[0-9０-９][0-9０-９,，]*\s*円|[¥￥]\s*[0-9]",t): errors.append("title contains price")
 for w in _BANNED_TITLE:
  if w in t: errors.append("title banned/template/experience: "+w)
 if existing_titles and t in [str(x).strip() for x in existing_titles]: errors.append("title duplicate")
 for w in _PLACEHOLDER:
  if w in h and not (mode=="yahoo_draft" and w.startswith("__")): errors.append("placeholder: "+w)
 if _re.search(r"(?<![0-9,])0\s*円|[¥￥]\s*0(?![0-9])",text): errors.append("price zero")
 prices=[int(x.replace(",","")) for x in _re.findall(r"([0-9][0-9,]*)\s*円",text)]
 if not prices: errors.append("price missing in body")
 if expected_price:
  if int(expected_price) not in prices: errors.append("price mismatch vs Rakuten API")
  if any(p!=int(expected_price) for p in prices): errors.append("non-API price in body: "+str(prices))
 if prices and not _re.search(r"[0-9][0-9,]*\s*円",text[:1200]): errors.append("price not in opening")
 imgs=_re.findall(r'<img[^>]+src=["\']([^"\']*)',h,_re.I)
 if not imgs: errors.append("image missing")
 for src in imgs:
  if not src.startswith("http") or "placeholder" in src or "example" in src: errors.append("broken image: "+src[:80])
 if expected_image and expected_image not in h: errors.append("image mismatch vs Rakuten API")
 if imgs and h.find("<img")>len(h)//2: errors.append("image not in first half")
 faq_heads=len(_re.findall(r"よくある質問|FAQ",text))
 if faq_heads==0: errors.append("FAQ heading missing")
 if faq_heads>2: errors.append("FAQ duplicated")
 pairs=_re.findall(r"Q\s*[0-9０-９]+[.．:：]?\s*(.+?)\s*A\s*[0-9０-９]+[.．:：]?\s*(.+?)(?=Q\s*[0-9０-９]+[.．:：]|$)",text,_re.S)
 if len(pairs)<3: errors.append("FAQ pairs < 3: %d"%len(pairs))
 seen=set()
 for q,a in pairs:
  q=q.strip();a=a.strip()
  if len(q)<8: errors.append("FAQ question too short/empty")
  if len(a)<15: errors.append("FAQ answer too short/empty")
  if q in seen: errors.append("FAQ duplicate question")
  seen.add(q)
  for g in _GENERIC_FAQ:
   if g in q or g in a: errors.append("generic FAQ: "+g)
 links=_re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',h,_re.I|_re.S)
 amazon=[(u,_strip(l).strip()) for u,l in links if "amazon." in u]
 rakuten=[(u,_strip(l).strip()) for u,l in links if "rakuten." in u]
 yahoo=[(u,_strip(l).strip()) for u,l in links if "yahoo." in u or "valuecommerce" in u]
 if mode=="public":
  if len(amazon)!=1: errors.append("Amazon button must be exactly 1: %d"%len(amazon))
  elif amazon[0][1]!="Amazonでも同じ商品を探す": errors.append("Amazon label mismatch: "+amazon[0][1])
  if not rakuten: errors.append("Rakuten CTA missing")
  if yahoo: errors.append("Yahoo link in public article")
 for u,l in links:
  if "Amazon" in l and "amazon." not in u: errors.append("CTA label/domain mismatch Amazon: "+u[:60])
  if "楽天" in l and "rakuten." not in u: errors.append("CTA label/domain mismatch Rakuten: "+u[:60])
  if "Yahoo" in l and not ("yahoo." in u or "valuecommerce" in u or u.startswith("__")): errors.append("CTA label/domain mismatch Yahoo: "+u[:60])
 for c in (categories or []):
  cs=str(c).strip()
  if not cs: errors.append("category empty")
  if cs.lower() in _BRANDS: errors.append("brand in category: "+cs)
  if _re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 &._-]*",cs): errors.append("category not Japanese genre: "+cs)
 return sorted(set(errors))
'''
s=read('quality_rules.py')
if 'dai確定ルール品質ゲート' not in s:
 s=re.sub(r'^def validate_quality\b','def _validate_quality_legacy',s,flags=re.M)
 write('quality_rules.py',s.rstrip()+'\n'+STRONG)
sub('daily_limit.py',r'"rakuten_main"\s*:\s*\d+','"rakuten_main": 15')
sub('daily_limit.py',r'"amazon_search_sub"\s*:\s*\d+','"amazon_search_sub": 0')
sub('daily_limit.py',r'"yahoo_draft"\s*:\s*\d+','"yahoo_draft": 5')
sub('rakuten_api.py',r'return self\._mock_items\([^)]*\)','return []')
sub('rakuten_api.py',r'return "注目アイテム"','return ""')
p='amazon_hatena_poster.py';s=read(p)
s=re.sub(r'.*review_count\s*<.*\n','',s)
s=re.sub(r'.*review_average\s*<.*\n','',s)
s=s.replace('item.get("itemCaption"','it.get("itemCaption"')
s=re.sub(r'cta_mode\s*=\s*"amazon"[^\n]*','cta_mode="rakuten"',s)
write(p,s)
p='article_generator.py';s=read(p)
s=re.sub(r'mode\s*=\s*"amazon" if cta_mode == "amazon" else "rakuten"','mode="rakuten"',s)
s=s.replace('def cta():','def cta(kind="rakuten"):')
s=re.sub(r'cta_url\s*=.*','cta_url=amazon_search_url if kind=="amazon" else affiliate_url',s,count=1)
s=re.sub(r'cta_label\s*=.*','cta_label="Amazonでも同じ商品を探す" if kind=="amazon" else "楽天市場で価格と在庫を見る"',s,count=1)
parts=s.split('parts.append(cta())')
if len(parts)>=3:
 s=parts[0]+'parts.append(cta())'+parts[1]+'parts.append(cta("amazon"))'+'parts.append(cta())'.join(parts[2:])
s=s.replace('価格・在庫・配送・保証など購入前に気になる点','この商品の仕様・使い方・付属品など商品説明に根拠がある点だけ')
for bad in ['導入したことで日常がどう劇的に変わったか','使ってみて分かった','実力を確かめた','掘り下げた']:
 s=s.replace(bad,'商品説明の根拠に基づいて説明する')
if 'from quality_rules import validate_quality as _strong_validate' not in s:
 s=re.sub(r'^def validate_quality\b','def _validate_quality_local',s,flags=re.M)
 s+='\nfrom quality_rules import validate_quality as _strong_validate\n\ndef validate_quality(title,html,categories=None,existing_titles=None,**kw):\n return _strong_validate(title,html,categories,existing_titles,**kw)\n'
write(p,s)
p='draft_poster.py';s=read(p)
s=re.sub(r'post_entry\(\s*\n\s*print\([^)]*\)\s*\n\s*time\.sleep\(600\)\s*\n','post_entry(\n',s)
s=re.sub(r'placeholder_affiliate_url\s*=\s*item[^\n]*','placeholder_affiliate_url="__YAHOO_AFFILIATE_URL__"',s)
if 'POST_INTERVAL_SEC = 600' not in s:
 s=s.replace('import time','import time\nPOST_INTERVAL_SEC = 600',1)
write(p,s)
p='article_formatter.py';s=read(p)
s=s.replace('Amazonでチェックする','Amazonでも同じ商品を探す')
write(p,s)
p='amazon_api.py';s=read(p)
if 'models.github.ai' in s:
 s=re.sub(r'https://models\.github\.ai[^"\']*','https://invalid.local/gemini-only',s);write(p,s)
p='.github/workflows/auto_post.yml';s=read(p)
s=re.sub(r"cron:\s*'[^']*'","cron: '5 0-14 * * *'",s,count=1)
s=re.sub(r'.*(GROQ_API_KEY|OPENROUTER_API_KEY|HF_API_TOKEN|HUGGINGFACE).*\n','',s)
s=re.sub(r'.*POST_PLATFORM.*\n','',s)
s=re.sub(r'.*post_platform.*\n','',s)
write(p,s)
p='.github/workflows/yahoo_draft.yml';s=read(p)
s=re.sub(r'.*(GROQ_API_KEY|OPENROUTER_API_KEY|HF_API_TOKEN).*\n','',s)
write(p,s)
print('CHANGED',changed)
TEST=r'''
import json,os,pathlib,sys
from rakuten_api import RakutenAPI
from article_generator import ArticleGenerator
from quality_rules import validate_quality,category_for_title
KEYWORDS=["電気ケトル","サーキュレーター","電動歯ブラシ","炊飯器","空気清浄機","除湿機","掃除機"]
def main():
 n=int(os.getenv("TEST_COUNT","3"));out=pathlib.Path("test_output");out.mkdir(exist_ok=True)
 api=RakutenAPI();gen=ArticleGenerator();results=[];titles=[]
 for kw in KEYWORDS:
  if len(results)>=n: break
  items=api.search_items(kw);print(f"[RakutenAPI] keyword={kw} items={len(items)}",flush=True)
  for it in items:
   if len(results)>=n: break
   price=int(it.get("price") or 0);name=it.get("name") or ""
   print(f"[RakutenAPI] candidate price={price} name={name[:40]}",flush=True)
   if price<=0 or not it.get("image_url") or not it.get("url") or not name: continue
   cat=category_for_title(name)
   art=gen.generate_review_article(product_name=name,price=price,image_url=it["image_url"],affiliate_url=it["url"],features=it.get("features") or it.get("caption") or "",brand=it.get("brand") or "",category=cat,cta_mode="rakuten",existing_titles=titles)
   if art.get("llm_failed"):
    print("[SKIP] llm_failed",flush=True);continue
   errors=validate_quality(art["title"],art["html"],[cat],titles,expected_price=price,expected_image=it["image_url"])
   idx=len(results)+1
   (out/f"article_{idx}.html").write_text(art["html"],encoding="utf-8")
   results.append({"index":idx,"keyword":kw,"product_name":name,"price":price,"image_url":it["image_url"],"url":it["url"],"title":art["title"],"category":cat,"errors":errors})
   titles.append(art["title"]);print(f"[AUDIT {idx}] title={art['title']} price={price} category={cat} errors={errors}",flush=True)
 (out/"audit.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
 print(f"[TEST] generated={len(results)}/{n} pass={sum(1 for r in results if not r['errors'])}")
 if len(results)<n or any(r["errors"] for r in results): sys.exit(1)
if __name__=="__main__": main()
'''
write('test_generate.py',TEST)
YML='''name: Test Generate (no publish)
on:
  workflow_dispatch:
    inputs:
      count:
        description: "count"
        default: "3"
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 60
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install requests beautifulsoup4
      - name: Generate only (no publish)
        env:
          RAKUTEN_APP_ID: ${{ secrets.RAKUTEN_APP_ID }}
          RAKUTEN_ACCESS_KEY: ${{ secrets.RAKUTEN_ACCESS_KEY }}
          RAKUTEN_AFFILIATE_ID: ${{ secrets.RAKUTEN_AFFILIATE_ID }}
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          TEST_COUNT: ${{ inputs.count }}
        run: python test_generate.py
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: test-articles
          path: test_output/
'''
write('.github/workflows/test_generate.yml',YML)
import py_compile
for f in ['quality_rules.py','daily_limit.py','rakuten_api.py','amazon_hatena_poster.py','article_generator.py','draft_poster.py','article_formatter.py','test_generate.py']:
 py_compile.compile(f,doraise=True);print('COMPILE OK',f)
print('CHANGED2',changed)
s=read('quality_rules.py')
s=s.replace('_orig_validate_quality = validate_quality','_orig_validate_quality = _validate_quality_legacy')
s=s.replace('_orig_validate = validate_quality','_orig_validate = _validate_quality_legacy')
write('quality_rules.py',s)
import importlib
for m in ['quality_rules','article_generator','draft_poster','test_generate']:
 importlib.import_module(m);print('IMPORT OK',m)
from quality_rules import validate_quality
bad=validate_quality('使い心地を検証',"<p>0円</p><h2>よくある質問</h2><p>Q1. A1. Q2. A2. Q3. A3.</p>",['家電'])
print('GATE BAD CASE',bad);assert bad
