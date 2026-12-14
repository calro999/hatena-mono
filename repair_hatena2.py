import time
# -*- coding: utf-8 -*-
"""はてな既存記事の監査・自動修正（削除しない）実物API版
MODE=audit | test_draft | repair_public | repair_drafts
公開12件=楽天9+Amazon検索3、Yahoo下書き3件。
不合格はURLを残したまま既存ジャンル内商品で再生成しAtomPub PUT更新。
"""
import os, re, sys, time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape
import requests
from hatena_api import HatenaAPI
from quality_rules import validate_quality, KEYWORD_CATEGORIES, category_for_keyword, extract_brand, BANNED_ITEM_WORDS

NS = {"atom": "http://www.w3.org/2005/Atom", "app": "http://www.w3.org/2007/app"}
JST = timezone(timedelta(hours=9))
TODAY = datetime.now(JST).strftime("%Y-%m-%d")
MODE = os.environ.get("MODE", "audit")
RAKUTEN_API_URL = "https://openapi.rakuten.co.jp/ichibams/api/IchibaItem/Search/20260401"

def make_api():
    return HatenaAPI(os.environ["HATENA_ID"], os.environ["HATENA_BLOG_ID"], os.environ["HATENA_API_KEY"])

def fetch_entries(api):
    entries = []
    url = f'https://blog.hatena.ne.jp/{api.hatena_id}/{api.blog_id}/atom/entry'
    for _ in range(5):
        r = requests.get(url, headers=api._get_wsse_headers(), timeout=30)
        print(f"feed GET {r.status_code}")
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
            entries.append({"id": txt("id"), "title": txt("title"), "content": txt("content"),
                            "published": txt("published"), "updated": txt("updated"),
                            "categories": [c.get("term") for c in e.findall("atom:category", NS)],
                            "draft": (draft_el.text == "yes") if draft_el is not None else False,
                            "url": links.get("alternate", ""), "edit_url": links.get("edit", "")})
        nxt = None
        for ln in root.findall("atom:link", NS):
            if ln.get("rel") == "next":
                nxt = ln.get("href")
        if not nxt:
            break
        if entries and entries[-1]["published"][:10] < TODAY:
            break
        url = nxt
    return entries

def today_entries(entries):
    pub = sorted([e for e in entries if not e["draft"] and e["published"].startswith(TODAY)], key=lambda x: x["published"])
    dr = sorted([e for e in entries if e["draft"] and (e["published"].startswith(TODAY) or e["updated"].startswith(TODAY))], key=lambda x: x["published"])
    return pub, dr

def audit(entries, label):
    titles = [e["title"] for e in entries]
    ok = 0
    for e in entries:
        errors = validate_quality(e["title"], e["content"], e["categories"], [t for t in titles if t != e["title"]])
        if not errors: ok += 1
        print(f"[{label}] {'PASS' if not errors else 'FAIL ' + '; '.join(errors)} | {e['published']} | {e['categories']} | {e['title']} | {e['url']}")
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

def fetch_items(keyword):
    params = {"applicationId": os.environ.get("RAKUTEN_APP_ID"), "accessKey": os.environ.get("RAKUTEN_ACCESS_KEY"),
              "affiliateId": os.environ.get("RAKUTEN_AFFILIATE_ID"), "keyword": keyword, "hits": 30,
              "format": "json", "formatVersion": 2, "sort": "-reviewCount", "imageFlag": 1}
    headers = {"Authorization": "Bearer " + os.getenv("RAKUTEN_ACCESS_KEY", ""), "Origin": "https://mono-repo.hatenablog.jp", "Referer": "https://mono-repo.hatenablog.jp/"}
    r = requests.get(RAKUTEN_API_URL, params=params, headers=headers, timeout=20)
    if r.status_code != 200:
        print(f"楽天APIエラー {r.status_code} {r.text[:200]}"); return []
    out = []
    for it in r.json().get("Items", []):
        name = it.get("itemName", ""); price = it.get("itemPrice") or 0
        rc = it.get("reviewCount") or 0; ra = it.get("reviewAverage") or 0
        img = ""
        for im in (it.get("mediumImageUrls") or []):
            img = im.get("imageUrl", "") if isinstance(im, dict) else str(im)
            if img: break
        if not name or price <= 0 or not img or rc < 30 or ra < 4.0:
            continue
        if any(w in name for w in BANNED_ITEM_WORDS):
            continue
        if keyword not in name and keyword not in (it.get("itemCaption") or ""):
            continue
        it["_image"] = img; out.append(it)
    out.sort(key=lambda x: x.get("reviewCount", 0), reverse=True)
    print(f"楽天API {keyword}: 閾値通過{len(out)}件")
    return out

def generate_one(slot, existing_titles, used_names, seed):
    from article_generator import ArticleGenerator
    keywords = list(KEYWORD_CATEGORIES.keys())
    gen = ArticleGenerator()
    for ki in range(len(keywords)):
        kw = keywords[(seed + ki) % len(keywords)]
        for item in fetch_items(kw):
            name = item.get("itemName", "")
            core = re.sub(r"【[^】]*】", "", name)[:24]
            if core in used_names or any(core[:16] in t for t in existing_titles):
                continue
            product = {"title": name, "name": name, "brand": extract_brand(name), "shop_name": item.get("shopName", ""),
                       "price": item.get("itemPrice"), "url": item.get("affiliateUrl") or item.get("itemUrl"),
                       "rakuten_url": item.get("affiliateUrl") or item.get("itemUrl"), "image_url": item.get("_image") or "",
                       "features": [(item.get("itemCaption") or "")[:120], f"レビュー{item.get('reviewCount',0)}件・評価{item.get('reviewAverage',0)}"],
                       "caption": item.get("itemCaption") or "", "keyword": kw, "category": category_for_keyword(kw),
                       "cta_mode": "amazon" if slot == "amazon" else "rakuten", "existing_titles": existing_titles}
            title = gen.generate_title(product, existing_titles=existing_titles)
            html = gen.generate_review_article(product, image_url=product["image_url"])
            if product.get("llm_failed"):
                print("LLM failed, skip product"); continue
            if product.get("generated_title"):
                title = product["generated_title"]
            errors = validate_quality(title, html, [product["category"]], existing_titles)
            print(f"生成候補 slot={slot} kw={kw} title={title} errors={errors}")
            used_names.add(core)
            if errors:
                continue
            return title, html, [product["category"]], name
    return None

def main():
    api = make_api()
    entries = fetch_entries(api)
    pub, dr = today_entries(entries)
    print(f"本日 {TODAY} 公開{len(pub)}件 下書き{len(dr)}件 (feed{len(entries)}件)")
    if MODE == "audit":
        ok_pub = audit(pub, "公開"); ok_dr = audit(dr, "下書き")
        print(f"構成: 公開{len(pub)}/15 下書き{len(dr)}/5")
        if os.environ.get("STRICT") == "1" and not (len(pub) == 15 and ok_pub == 15 and len(dr) >= 3 and ok_dr >= 3):
            sys.exit(1)
        return
    if MODE == "test_draft":
        existing = [e["title"] for e in pub]; used = set()
        for i, slot in enumerate(["rakuten", "amazon"]):
            got = generate_one(slot, existing, used, seed=3 + i * 7)
            if not got:
                print(f"テスト生成失敗 slot={slot}"); sys.exit(1)
            title, html, cats, name = got
            print(f"=== TEST {slot} ===\nタイトル: {title}\nカテゴリー: {cats}\n商品: {name}\n本文冒頭: {re.sub('<[^>]+>', ' ', html)[:600]}")
            print("CTA:", re.findall(r'href="([^"]+)"[^>]*>([^<]+)</a>', html))
            existing.append(title)
        print("テスト生成OK")
        return
    if MODE == "repair_public":
        slots = ["rakuten"]*12 + ["amazon"] * 3
        all_titles = [e["title"] for e in pub]
        keep = {}; existing_titles = []
        for idx, e in enumerate(pub[:15]):
            slot = slots[idx] if idx < len(slots) else 'rakuten'
            errors = validate_quality(e["title"], e["content"], e["categories"], [t for t in all_titles if t != e["title"]])
            cta_ok = ("amazon.co.jp" in e["content"]) if slot == "amazon" else ("rakuten.co.jp" in e["content"] and "Amazonでチェック" not in e["content"])
            if not errors and cta_ok:
                keep[idx] = e; existing_titles.append(e["title"])
                print(f"KEEP [{idx}] slot={slot} {e['title']}")
        used = set(); repaired = []
        for idx in range(max(15, len(pub))):
            if idx in keep:
                continue
            slot = slots[idx] if idx < len(slots) else 'rakuten'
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
                url = api.post_entry(title, html, is_draft=False, categories=cats)
                print("POST_INTERVAL wait 600s")
                time.sleep(600)
                print(f"投稿結果: {url}")
                if url: repaired.append((url, title))
            existing_titles.append(title); time.sleep(2)
        print(f"修正/補充 {len(repaired)}件:")
        for u, t in repaired: print(f" - {t} {u}")
        pub2, dr2 = today_entries(fetch_entries(api))
        print(f"修正後 公開{len(pub2)}件 下書き{len(dr2)}件")
        ok = audit(pub2, "公開(修正後)")
        if ok < 15:
            sys.exit(1)
        return
    if MODE == "repair_drafts":
        from yahoo_researcher import YahooResearcher
        from article_formatter import DraftArticleFormatter
        existing = [e["title"] for e in pub] + [e["title"] for e in dr]
        for e in dr:
            errors = validate_quality(e["title"], e["content"], e["categories"], [t for t in existing if t != e["title"]])
            if not errors:
                print(f"KEEP draft {e['title']}"); continue
            print(f"REPAIR draft 旧:{e['title']} errors={errors}")
            researcher = YahooResearcher(); formatter = DraftArticleFormatter()
            _pool = []
            for _ in range(5):
                _pool += researcher.search_items(researcher.get_random_query('mono'), hits=20)
            items = [i for i in _pool if (i.get('review_count') or 0) >= 20 and (i.get('review_rate') or 0) >= 4.0 and i.get('price') and i.get('images')]
            done = False
            for item in items[:5]:
                title, html = formatter.generate_article(item, item.get("url") or "")
                cats = [item.get("category") or "ガジェット"]
                errs = validate_quality(title, html, cats, existing)
                print(f" 下書き候補 {title} errors={errs}")
                if errs: continue
                if put_entry(api, e, title, html, cats, draft=True):
                    existing.append(title); done = True; break
            if not done:
                print(" 下書き修正失敗")
        pub2, dr2 = today_entries(fetch_entries(api))
        need = 5 - len(dr2)
        print(f"下書き現在{len(dr2)}件 不足{need}件")
        for _ in range(max(0, need)):
            import draft_poster
            draft_poster.main(); time.sleep(2)
        pub3, dr3 = today_entries(fetch_entries(api))
        print(f"最終 公開{len(pub3)}件 下書き{len(dr3)}件")
        ok = audit(dr3, "下書き(最終)")
        if len(dr3) < 5 or ok<5:
            sys.exit(1)
        return
    print(f"不明なMODE: {MODE}"); sys.exit(2)

if __name__ == "__main__":
    main()
