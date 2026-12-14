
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
  items=api.search_items(kw);print(f"[RakutenAPI] keyword={kw} items={len(items)} prices={[i.get('price') for i in items[:5]]}",flush=True)
  for it in items:
   if len(results)>=n: break
   price=int(it.get("price") or 0);name=it.get("name") or ""
   if price<=0 or not it.get("image_url") or not it.get("url") or not name: continue
   cat=category_for_title(name)
   target=dict(it);target.setdefault("title",name);target.setdefault("caption",it.get("features") or "")
   art=gen.generate_review_article(target,image_url=it["image_url"],affiliate_url=it["url"],category=cat,cta_mode="rakuten",existing_titles=titles)
   if isinstance(art,dict) and art.get("llm_failed"):
    print("[SKIP] llm_failed",flush=True);continue
   title=art.get("title") if isinstance(art,dict) else ""
   html=art.get("html") if isinstance(art,dict) else str(art)
   errors=validate_quality(title,html,[cat],titles,expected_price=price)
   idx=len(results)+1;(out/f"article_{idx}.html").write_text(html,encoding="utf-8")
   results.append({"index":idx,"keyword":kw,"product_name":name,"price":price,"image_url":it["image_url"],"url":it["url"],"title":title,"category":cat,"errors":errors})
   titles.append(title);print(f"[AUDIT {idx}] title={title} price={price} category={cat} errors={errors}",flush=True)
 (out/"audit.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
 print(f"[TEST] generated={len(results)}/{n} pass={sum(1 for r in results if not r['errors'])}")
 if len(results)<n or any(r["errors"] for r in results): sys.exit(1)
if __name__=="__main__": main()
