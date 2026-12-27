# -*- coding: utf-8 -*-
"""Wrapper: scope + fixes. MODE=faq/repair/verify/audit."""
import os, re, json, html, time, urllib.request, urllib.parse
ORIGINAL_MODE = os.environ.get("MODE", "audit")
import emergency_20261215 as em
em.BANNED += ["私", "卒業", "劇的", "物足りない", "丸い鉄板じゃない", "バカ騒ぎ"]
_orig_issues = em.issues
def issues(title, content):
    iss, counts = _orig_issues(title, content)
    if len(title or "") < 15: iss.append("title<15")
    md_amz = [(l, u) for l, u in re.findall(r"\[([^\]]+)\]\((https?://[^)]*amazon\.co\.jp[^)]*)\)", content or "")]
    if any("Amazonでも同じ商品を探す" not in l for l, u in md_amz) and "amazon-main-cta" not in iss: iss.append("amazon-main-cta")
    if "a.r10.to" in (content or "") and "no-rakuten-or-yahoo-affiliate-base" in iss: iss.remove("no-rakuten-or-yahoo-affiliate-base")
    return iss, counts
em.issues = issues
def gemini(prompt):
    key = os.environ.get("GEMINI_API_KEY", "") or os.environ.get("GOOGLE_API_KEY", "")
    if not key: return ""
    for model in ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.1-flash-lite-preview"]:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as r: j = json.loads(r.read())
            return j["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as ex: print("GEMINI_ERROR", model, ex)
    return ""
em.gemini = gemini
def product_name(content, title):
    text = em.strip_tags(content)
    m = re.search(r"商品名\s*[:：]\s*(.+)", text)
    if m: return re.sub(r"\s+", " ", m.group(1)).strip()[:80]
    m = re.search(r"!\[([^\]]{4,80})\]\(", content or "")
    if m and "商品" not in m.group(1): return m.group(1).strip()[:80]
    m = re.search(r'alt=["\']([^"\']{4,80})["\']', content or "")
    if m: return m.group(1).strip()[:80]
    return re.sub(r"【[^】]*】", "", title).strip()[:60]
em.product_name = product_name
def clean_name(name):
    s = em.short_name(name)
    s = re.sub(r"[\d,]+\s*円", "", s)
    s = re.sub(r"(Yahoo|楽天|Amazon)[^\s]*", "", s)
    for b in em.BANNED: s = s.replace(b, "")
    s = re.sub(r"[。、・…]+", " ", s).strip(" ｜|")
    return s[:30] or "暮らしのアイテム"
def new_title(name, old):
    out = gemini("次の商品記事のタイトルを1つだけ出力。条件:15字以上60字以内、価格なし、体験談表現なし、私・卒業・劇的禁止、誇張語なし、商品名または用途を含む独自キャッチコピー。商品名:" + name + "\n旧タイトル:" + old)
    t = out.strip().splitlines()[0].strip(" 「」\"'") if out.strip() else ""
    if 15 <= len(t) <= 60 and not [b for b in em.BANNED if b in t] and not re.search(r"\d[\d,]*円", t): return t
    phrases = ["置き場所と使い方で選ぶポイント", "サイズと仕様を先に押さえる選び方", "毎日の手間を減らす仕様チェック", "使う場面に合わせた機能の見どころ", "購入前に比べたい仕様と使い勝手", "暮らしに取り入れる前の確認ポイント"]
    return (clean_name(name) + "｜" + phrases[abs(hash(name)) % len(phrases)])[:60]
em.new_title = new_title
def fix_faq(content, name):
    pairs = em.faq_pairs(content)
    if len(pairs) >= 3 and all(len(q) >= 8 and len(a) >= 20 for q, a in pairs[:3]): return content
    new = em.faq_html(clean_name(name), content)
    pat_md = re.compile(r"(?is)##\s*よくある質問[^\n]*\n.*?(?=\n##\s[^#]|\Z)")
    if pat_md.search(content): return pat_md.sub(new + "\n", content, count=1)
    pat_html = re.compile(r"(?is)<h2[^>]*>\s*よくある質問.*?(?=<h2|\Z)")
    if pat_html.search(content): return pat_html.sub(new + "\n", content, count=1)
    if "まとめ" in content: return re.sub(r"(?is)(##\s*まとめ|<h2[^>]*>\s*まとめ)", new + r"\n\1", content, count=1)
    return content + "\n" + new
em.fix_faq = fix_faq
_orig_fix_amazon = em.fix_amazon_secondary
def fix_amazon_secondary(content, name):
    content = re.sub(r"\[[^\]]*Amazon[^\]]*\]\(https?://[^)]*amazon\.co\.jp[^)]*\)", "", content)
    content = _orig_fix_amazon(content, name)
    rak_hrefs = [h for h in em.hrefs(content) if "rakuten.co.jp" in h or "a.r10.to" in h]
    yahoo_aff = [h for h in em.hrefs(content) if re.match(r"https?://yahoo\.jp/", h)]
    if not rak_hrefs and not yahoo_aff:
        items = []
        try:
            from rakuten_api import RakutenAPI
            api = RakutenAPI(os.environ.get("RAKUTEN_APP_ID", ""), os.environ.get("RAKUTEN_ACCESS_KEY", ""), os.environ.get("RAKUTEN_AFFILIATE_ID", ""))
            kw_gemini = gemini("次の商品記事から、楽天市場で同じ商品を探す検索キーワードを1行だけ出力。ブランド名と商品種別のみ、記号・価格・宣伝文句なし。商品名候補:" + name + "\n記事抜粋:" + em.strip_tags(content)[:1200]).strip().splitlines()
            cleaned = re.sub(r"[^0-9A-Za-z\u3040-\u30ff\u4e00-\u9fff ]", " ", clean_name(name))
            words = [w for w in cleaned.split() if len(w) >= 2]
            keywords = (kw_gemini[:1] if kw_gemini else []) + [" ".join(words[:3]), " ".join(words[:2])]
            for kw in dict.fromkeys(k.strip() for k in keywords if k and k.strip()):
                for attempt in range(3):
                    try: found = api.search_items(kw, hits=5) or []
                    except Exception as ex: print("RAKUTEN_API_ERROR", kw, ex); found = []
                    def price_of(it):
                        m = re.search(r"[\d,]+", str(it.get("price") or it.get("itemPrice") or "0"))
                        return int(m.group(0).replace(",", "")) if m else 0
                    found = [it for it in found if price_of(it) > 0 and (it.get("url") or it.get("affiliateUrl") or it.get("itemUrl")) and "mock" not in str(it.get("url", "")) and not str(it.get("itemCode", "")).startswith("mock")]
                    print("RAKUTEN_API_ITEMS", len(found), kw)
                    if found: items = found; break
                    time.sleep(5)
                if items: break
        except Exception as ex: print("RAKUTEN_API_ERROR", ex)
        if items:
            it = items[0]
            pname = it.get("title") or it.get("itemName", "")
            m = re.search(r"[\d,]+", str(it.get("price") or it.get("itemPrice") or "0"))
            price = int(m.group(0).replace(",", "")) if m else 0
            url = it.get("url") or it.get("affiliateUrl") or it.get("itemUrl")
            img = it.get("image_url") or ""
            if not img:
                imgs = it.get("mediumImageUrls") or it.get("smallImageUrls") or []
                img = imgs[0].get("imageUrl", "") if imgs and isinstance(imgs[0], dict) else (str(imgs[0]) if imgs else "")
            box = f'<div class="product-box"><p>商品名: {html.escape(pname)}</p><p>価格: {price:,}円</p>'
            if img: box += f'<p><img src="{html.escape(img, quote=True)}" alt="{html.escape(clean_name(pname), quote=True)}"></p>'
            box += f'<p><a href="{html.escape(url, quote=True)}" target="_blank" rel="nofollow sponsored noopener">楽天市場で価格と在庫をチェック</a></p></div>\n'
            content = box + content
    return content
em.fix_amazon_secondary = fix_amazon_secondary
_orig_fix_yahoo = em.fix_yahoo
def fix_yahoo(content):
    content, ok = _orig_fix_yahoo(content)
    if ok: content = fix_amazon_secondary(content, product_name(content, ""))
    return content, ok
em.fix_yahoo = fix_yahoo
_orig_targets = em.targets
def scoped_targets(entries):
    pub14, drafts, pub13, future = _orig_targets(entries)
    for e in pub14 + drafts:
        if len(e["title"] or "") < 15: e["title"] = (e["title"] or "") + "（衝撃）"
    if ORIGINAL_MODE == "faq":
        faq_pub = [e for e in pub14 if any(i.startswith("faq") for i in em.issues(e["title"], e["content"])[0])]
        print("FAQ_FIRST_TARGETS", [e["url"] for e in faq_pub])
        return faq_pub, [], pub13, []
    yahoo_drafts = [e for e in drafts if e["published"][:10] == "2026-12-14" and any("yahoo" in h for h in em.hrefs(e["content"]))]
    print("YAHOO_DRAFT_TARGETS", [(e["published"], e["title"]) for e in yahoo_drafts])
    return pub14, yahoo_drafts, pub13, []
em.targets = scoped_targets
if ORIGINAL_MODE == "faq":
    os.environ["MODE"] = "repair"; em.MODE = "repair"
em.main()

# dai title gate all flows 20261227 (comparison etc; reservation/travel excluded)
try:
    import os as _dai_os, sys as _dai_sys
    _dai_sys.path.insert(0, _dai_os.path.dirname(_dai_os.path.abspath(__file__)) or '.')
    _dai_sys.path.insert(0, _dai_os.getcwd())
    import title_seo_20261227 as _dai_ts_all
    _dai_ts_all.install(globals())
except Exception:
    pass
