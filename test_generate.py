import json,os,pathlib,sys
from rakuten_api import RakutenAPI
from article_generator import ArticleGenerator
from quality_rules import validate_quality,category_for_title
KEYWORDS=["電気ケトル","サーキュレーター","電動歯ブラシ","炊飯器","空気清浄機","除湿機","掃除機"]
def parse_price(v):
 return int(''.join(c for c in str(v or 0) if c.isdigit()) or 0)
def pick(it,*keys):
 for k in keys:
  if it.get(k): return it[k]
 return ""
def main():
 n=int(os.getenv("TEST_COUNT","3"));out=pathlib.Path("test_output");out.mkdir(exist_ok=True)
 api=RakutenAPI();gen=ArticleGenerator();results=[];titles=[];attempts=[]
 for kw in KEYWORDS:
  if len(results)>=n: break
  items=api.search_items(kw);print(f"[RakutenAPI] keyword={kw} items={len(items)} prices={[i.get('price') for i in items[:5]]} keys={sorted(items[0].keys()) if items else []}",flush=True)
  for it in items:
   if len(results)>=n or len(attempts)>=15: break
   price=parse_price(pick(it,"price","itemPrice"));name=pick(it,"name","itemName","title")
   image=pick(it,"image_url","imageUrl","image","mediumImageUrl")
   url=pick(it,"url","affiliateUrl","affiliate_url","itemUrl")
   if price<=0 or not image or not url or not name: continue
   cat=category_for_title(name)
   target=dict(it);target.update({"name":name,"title":name,"price":price,"image_url":image,"url":url,"caption":pick(it,"caption","features","itemCaption")})
   art=gen.generate_review_article(target,image_url=image,affiliate_url=url,category=cat,cta_mode="rakuten",existing_titles=titles)
   if isinstance(art,dict) and art.get("llm_failed"):
    attempts.append({"keyword":kw,"product_name":name,"price":price,"errors":["llm_failed"]});print("[SKIP] llm_failed",flush=True);continue
   title=art.get("title") if isinstance(art,dict) else ""
   html=art.get("html") if isinstance(art,dict) else str(art)
   errors=validate_quality(title,html,[cat],titles,expected_price=price)
   attempts.append({"keyword":kw,"product_name":name,"price":price,"title":title,"category":cat,"errors":errors})
   print(f"[ATTEMPT] title={title} price={price} category={cat} errors={errors}",flush=True)
   if errors: continue
   idx=len(results)+1;(out/f"article_{idx}.html").write_text(html,encoding="utf-8")
   results.append({"index":idx,"keyword":kw,"product_name":name,"price":price,"image_url":image,"url":url,"title":title,"category":cat,"errors":errors})
   titles.append(title)
 (out/"audit.json").write_text(json.dumps({"results":results,"attempts":attempts},ensure_ascii=False,indent=2),encoding="utf-8")
 print(f"[TEST] generated={len(results)}/{n} attempts={len(attempts)} pass={sum(1 for r in results if not r['errors'])}")
 if len(results)<n: sys.exit(1)
if __name__=="__main__": main()
