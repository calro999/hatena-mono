# -*- coding: utf-8 -*-
"""はてな既存記事の監査・自動修正（削除しない）
MODE=audit | test_draft | repair_public | repair_drafts
公開12件 = 楽天9 + Amazon検索3、Yahoo下書き3件を本日分として担保する。
不合格記事は記事URLを残したまま、既存ジャンル内の妥当な商品で再生成してPUT更新する。
"""
import os, re, sys, time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape
import requests
from hatena_api import HatenaAPI
from quality_rules import validate_quality, KEYWORD_CATEGORIES, category_for_keyword, extract_brand

NS = {"atom": "http://www.w3.org/2005/Atom", "app": "http://www.w3.org/2007/app"}
JST = timezone(timedelta(hours=9))
TODAY = datetime.now(JST).strftime("%Y-%m-%d")
MODE = os.environ.get("MODE", "audit")

def fetch_entries(api):
    entries = []
    url = api.collection_url
    for _ in range(5):
        r = requests.get(url, headers=api._get_wsse_headers(), timeout=30)
        print(f"feed GET {r.status_code} {url}")
        if r.status_code != 200:
            print(r.text[:500]); break
        root = ET.fromstring(r.content)
        for e in root.findall("atom:entry", NS):
            def txt(tag):
                el = e.find(f"atom:{tag}", NS)
                return el.text if el is not None and el.text else ""
            draft_el = e.find("app:control/app:draft", NS)
            links = {}
            for ln in e.findall("atom:link", NS):
                links[ln.get("rel") or "alternate"] = ln.get("href")
            entries.append({
                "id": txt("id"), "title": txt("title"), "content": txt("content"),
                "published": txt("published"), "updated": txt("updated"),
                "categories": [c.get("term") for c in e.findall("atom:category", NS)],
                "draft": (draft_el.text == "yes") if draft_el is not None else False,
                "url": links.get("alternate", ""), "edit_url": links.get("edit", ""),
            })
        nxt = None
        for ln in root.findall("atom:link", NS):
            if ln.get("rel") == "next":
                nxt = ln.get("href")
        if not nxt or any(en["published"].startswith(TODAY) is False and en["published"] < TODAY for en in entries[-5:]):
            break
        url = nxt
    return entries

def today_entries(entries):
    pub = [e for e in entries if not e["draft"] and e["published"].startswith(TODAY)]
    dr = [e for e in entries if e["draft"] and (e["published"].startswith(TODAY) or e["updated"].startswith(TODAY))]
    pub.sort(key=lambda x: x["published"])
    dr.sort(key=lambda x: x["published"])
    return pub, dr

def audit(entries, label):
    titles = [e["title"] for e in entries]
    ok = 0
    for e in entries:
        others = [t for t in titles if t != e["title"]]
        errors = validate_quality(e["title"], e["content"], e["categories"], others)
        status = "PASS" if not errors else "FAIL " + "; ".join(errors)
        if not errors: ok += 1
        print(f"[{label}] {status} | {e['published']} | {e['categories']} | {e['title']} | {e['url']}")
    print(f"[{label}] {ok}/{len(entries)} PASS")
    return ok

def put_entry(api, entry, title, html, categories, draft):
    cats = "".join(f'<category term="{escape(c)}"/>' for c in categories)
    published = f"<published>{escape(entry['published'])}</published>" if entry.get("published") else ""
    xml = f"""<?xml version="1.0" encoding="utf-8"?>
<entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app">
<title>{escape(title)}</title>
<content type="text/html">{escape(html)}</content>
{cats}
{published}
<app:control><app:draft>{'yes' if draft else 'no'}</app:draft></app:control>
</entry>"""
    headers = api._get_wsse_headers()
    headers["Content-Type"] = "application/atom+xml; charset=utf-8"
    r = requests.put(entry["edit_url"], headers=headers, data=xml.encode("utf-8"), timeout=30)
    print(f"PUT {r.status_code} {entry['url']} -> {title}")
    if r.status_code not in (200, 201):
        print(r.text[:800])
    return r.status_code in (200, 201)

def build_item(item, keyword, slot):
    name = item.get("itemName", "")
    return {
        "title": name, "name": name,
        "brand": extract_brand(name), "shop_name": item.get("shopName", ""),
        "price": item.get("itemPrice"), "url": item.get("affiliateUrl") or item.get("itemUrl"),
        "rakuten_url": item.get("affiliateUrl") or item.get("itemUrl"),
        "image_url": item.get("_image") or "",
        "features": [(item.get("itemCaption") or "")[:120],
                     f"レビュー{item.get('reviewCount',0)}件・評価{item.get('reviewAverage',0)}"],
        "caption": item.get("itemCaption") or "",
        "keyword": keyword, "category": category_for_keyword(keyword),
        "cta_mode": "amazon" if slot == "amazon" else "rakuten",
        "review_count": item.get("reviewCount", 0), "review_average": item.get("reviewAverage", 0),
    }

def generate_one(slot, existing_titles, used_names, seed):
    from amazon_hatena_poster import fetch_rakuten_items
    from article_generator import ArticleGenerator
    app_id = os.environ.get("RAKUTEN_APP_ID"); access_key = os.environ.get("RAKUTEN_ACCESS_KEY")
    affiliate_id = os.environ.get("RAKUTEN_AFFILIATE_ID")
    keywords = list(KEYWORD_CATEGORIES.keys())
    gen = ArticleGenerator()
    for ki in range(len(keywords)):
        kw = keywords[(seed + ki) % len(keywords)]
        items = fetch_rakuten_items(kw, app_id, access_key, affiliate_id)
        for item in items:
            name = item.get("itemName", "")
            core = re.sub(r"【[^】]*】", "", name)[:24]
            if core in used_names or any(core[:16] in t for t in existing_titles):
                continue
            product = build_item(item, kw, slot)
            product["existing_titles"] = existing_titles
            title = gen.generate_title(product, existing_titles=existing_titles)
            html = gen.generate_review_article(product, keyword=kw, category=product["category"], image_url=product["image_url"])
            if product.get("generated_title"):
                title = product["generated_title"]
            errors = validate_quality(title, html, [product["category"]], existing_titles)
            print(f"生成候補 slot={slot} kw={kw} title={title} errors={errors}")
            if errors:
                used_names.add(core); continue
            used_names.add(core)
            return title, html, [product["category"]], name
    return None

def main():
    api = HatenaAPI()
    entries = fetch_entries(api)
    pub, dr = today_entries(entries)
    print(f"本日 {TODAY} 公開{len(pub)}件 下書き{len(dr)}件 (feed取得{len(entries)}件)")
    if MODE == "audit":
        ok_pub = audit(pub, "公開")
        ok_dr = audit(dr, "下書き")
        print(f"構成: 公開{len(pub)}/12 下書き{len(dr)}/3")
        if os.environ.get("STRICT") == "1" and not (len(pub) == 12 and ok_pub == 12 and len(dr) >= 3 and ok_dr >= 3):
            sys.exit(1)
        return
    if MODE == "test_draft":
        existing = [e["title"] for e in pub]
        used = set()
        for i, slot in enumerate(["rakuten", "amazon"]):
            got = generate_one(slot, existing, used, seed=3 + i * 7)
            if not got:
                print(f"テスト生成失敗 slot={slot}"); sys.exit(1)
            title, html, cats, name = got
            print(f"=== TEST {slot} ===\nタイトル: {title}\nカテゴリー: {cats}\n商品: {name}\n本文冒頭: {re.sub('<[^>]+>', ' ', html)[:600]}")
            print("CTA:", re.findall(r'href="([^"]+)"[^>]*>([^<]+)</a>', html))
            existing.append(title)
        print("テスト生成OK（下書き投稿はせず生成・検証のみ）")
        return
    if MODE == "repair_public":
        existing_titles = []
        used = set()
        repaired = []
        # まず合格記事のタイトルを確保
        slots = ["rakuten"] * 9 + ["amazon"] * 3
        keep = {}
        all_titles = [e["title"] for e in pub]
        for idx, e in enumerate(pub[:12]):
            slot = slots[idx] if idx < 12 else "rakuten"
            errors = validate_quality(e["title"], e["content"], e["categories"], [t for t in all_titles if t != e["title"]])
            cta_ok = ("amazon.co.jp" in e["content"]) if slot == "amazon" else ("rakuten.co.jp" in e["content"])
            if not errors and cta_ok:
                keep[idx] = e; existing_titles.append(e["title"])
                print(f"KEEP [{idx}] slot={slot} {e['title']}")
        for idx in range(12):
            slot = slots[idx]
            if idx in keep:
                continue
            got = generate_one(slot, existing_titles, used, seed=idx * 3 + 1)
            if not got:
                print(f"修正生成失敗 idx={idx} slot={slot}"); continue
            title, html, cats, name = got
            if idx < len(pub):
                e = pub[idx]
                print(f"REPAIR [{idx}] slot={slot} 旧:{e['title']} -> 新:{title} ({e['url']})")
                if put_entry(api, e, title, html, cats, draft=False):
                    repaired.append((e["url"], title))
            else:
                print(f"SUPPLEMENT [{idx}] slot={slot} 新規:{title}")
                url = api.post_entry(title=title, content=html, draft=False, categories=cats)
                print(f"投稿結果: {url}")
                if url: repaired.append((url, title))
            existing_titles.append(title)
            time.sleep(2)
        print(f"修正/補充 {len(repaired)}件:")
        for u, t in repaired: print(f" - {t} {u}")
        entries2 = fetch_entries(api); pub2, dr2 = today_entries(entries2)
        print(f"修正後 公開{len(pub2)}件 下書き{len(dr2)}件")
        ok = audit(pub2, "公開(修正後)")
        if len(pub2) != 12 or ok != 12:
            sys.exit(1)
        return
    if MODE == "repair_drafts":
        # Yahoo下書き: 不合格は再生成してPUT、不足はdraft_posterで補充
        from yahoo_researcher import YahooResearcher
        from article_formatter import ArticleFormatter
        existing = [e["title"] for e in pub] + [e["title"] for e in dr]
        for e in dr:
            errors = validate_quality(e["title"], e["content"], e["categories"], [t for t in existing if t != e["title"]])
            if not errors:
                print(f"KEEP draft {e['title']}"); continue
            print(f"REPAIR draft 旧:{e['title']} errors={errors}")
            researcher = YahooResearcher(); formatter = ArticleFormatter()
            items = [i for i in researcher.fetch_yahoo_items() if (i.get("review_count") or 0) >= 20 and (i.get("review_rate") or 0) >= 4.0 and i.get("price") and i.get("image_url")]
            done = False
            for item in items[:5]:
                research = researcher.research_item(item)
                title, html = formatter.generate_article(item, research)
                cats = [item.get("category") or "ガジェット"]
                errs = validate_quality(title, html, cats, existing)
                print(f" 下書き候補 {title} errors={errs}")
                if errs: continue
                if put_entry(api, e, title, html, cats, draft=True):
                    existing.append(title); done = True; break
            if not done:
                print(" 下書き修正失敗")
        entries2 = fetch_entries(api); pub2, dr2 = today_entries(entries2)
        need = 3 - len(dr2)
        print(f"下書き現在{len(dr2)}件 不足{need}件")
        for _ in range(max(0, need)):
            import draft_poster
            draft_poster.main()
            time.sleep(2)
        entries3 = fetch_entries(api); pub3, dr3 = today_entries(entries3)
        print(f"最終 公開{len(pub3)}件 下書き{len(dr3)}件")
        ok = audit(dr3, "下書き(最終)")
        if len(dr3) < 3 or ok < 3:
            sys.exit(1)
        return
    print(f"不明なMODE: {MODE}"); sys.exit(2)


# dai title gate all flows 20261227 (comparison etc; reservation/travel excluded)
try:
    import os as _dai_os, sys as _dai_sys
    _dai_sys.path.insert(0, _dai_os.path.dirname(_dai_os.path.abspath(__file__)) or '.')
    _dai_sys.path.insert(0, _dai_os.getcwd())
    import title_seo_20261227 as _dai_ts_all
    _dai_ts_all.install(globals())
except Exception:
    pass

if __name__ == "__main__":
    main()
