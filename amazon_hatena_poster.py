import time as _loop_time
_LOOP_GUARD_START=_loop_time.time()
_LOOP_GUARD_CANDIDATES=0
_LOOP_GUARD_FALLBACKS=0
import time
import os
if os.path.exists(".env"):
    with open(".env", "r", encoding="utf-8") as f:
        for line in f:
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k, v)
import sys
from amazon_api import AmazonPAAPI
from article_generator import ArticleGenerator
from image_generator import ImageGenerator
from hatena_api import HatenaAPI

def _dai_fallback_keyword(current_keyword):
    import os as _os, sys as _sys
    try:
        from quality_rules import KEYWORD_CATEGORIES as _KC
        _all = list(_KC.keys())
    except Exception:
        _all = []
    _tried = [x for x in _os.environ.get('DAI_TRIED_KEYWORDS', '').split(chr(10)) if x]
    if current_keyword and current_keyword not in _tried:
        _tried.append(str(current_keyword))
    _next = [k for k in _all if k not in _tried]
    if not _next or len(_tried) >= 5:
        print(f'[keyword-limit] Reached MAX_KEYWORDS=5 (tried={len(_tried)}); stopping run.', flush=True)
        _sys.exit(1)
    _env = dict(_os.environ)
    _env['SEARCH_KEYWORDS'] = _next[0]
    _env['DAI_TRIED_KEYWORDS'] = chr(10).join(_tried)
    print(f'候補不合格のため別キーワードへ切替: {current_keyword} -> {_next[0]}', flush=True)
    _os.execvpe(_sys.executable, [_sys.executable] + _sys.argv, _env)

def main():
    print("=== Starting Hatena Blog Auto Poster (Rakuten Main) ===")
    test_draft = os.environ.get("TEST_DRAFT", "false").lower() == "true"
    from daily_limit import get_next_public_slot
    slot = "rakuten_main" if test_draft else get_next_public_slot()
    if slot is None:
        print("Daily public post limit reached (9 rakuten_main + 3 amazon_search_sub = 12). Skipping.")
        return
    print(f"Selected daily slot: {slot}")
    print("=== Starting Amazon Hatena Blog Auto Poster ===")
    
    # 1. Load Configurations from environment variables
    # Amazon API settings
    amz_access_key = os.environ.get("AMAZON_ACCESS_KEY", "DUMMY_ACCESS_KEY")
    amz_secret_key = os.environ.get("AMAZON_SECRET_KEY", "DUMMY_SECRET_KEY")
    amz_associate_tag = os.environ.get("AMAZON_ASSOCIATE_TAG", "mattan0290c-22")
    amz_host = os.environ.get("AMAZON_HOST", "webservices.amazon.co.jp")
    amz_region = os.environ.get("AMAZON_REGION", "us-west-2")
    
    # Hatena API Settings
    hatena_id = os.environ.get("HATENA_ID", "DUMMY_ID")
    blog_id = os.environ.get("HATENA_BLOG_ID", "DUMMY_BLOG_ID")
    api_key = os.environ.get("HATENA_API_KEY", "")

    # Content Settings
    search_keywords = os.environ.get("SEARCH_KEYWORDS", "").strip()
    
    from quality_rules import KEYWORD_CATEGORIES as _KC
    trending_keywords = list(_KC.keys())
    
    if not search_keywords:
        import datetime
        now = datetime.datetime.now()
        # 日付 × 時刻帯でインデックスを決定（同日2回実行でも違うキーワードになる）
        idx = (now.toordinal() * 7 + now.hour) % len(trending_keywords)
        search_keywords = trending_keywords[idx]
        print(f"キーワード未指定 → 自動ローテーション: '{search_keywords}'")
    else:
        print(f"Using user provided keywords: '{search_keywords}'")

    # Check Hatena API configuration
    if not api_key:
        print("Warning: HATENA_API_KEY is not set. Running in DRY-RUN/DEMO mode.")
        dry_run = True
    else:
        dry_run = False

    # Initialize Hatena API Client first to check recent entries for duplication
    print("Initializing Hatena API Client...")
    hatena_client = HatenaAPI(
        hatena_id=hatena_id,
        blog_id=blog_id,
        api_key=api_key
    )
    
    recent_titles = hatena_client.get_recent_titles()
    recent_titles_str = " ".join(recent_titles).lower()

    # 2. Fetch Items directly from Rakuten Ichiba API (Main)
    print(f"Fetching items directly from Rakuten API (RakutenAPI) for keywords: '{search_keywords}'...")
    import requests as _req
    app_id = os.environ.get("RAKUTEN_APP_ID", "").strip()
    access_key = os.environ.get("RAKUTEN_ACCESS_KEY", "").strip()
    aff_id = os.environ.get("RAKUTEN_AFFILIATE_ID", "").strip()
    items = []
    MAX_KEYWORDS = 5
    for kw in ([search_keywords] + list(__import__("quality_rules").KEYWORD_CATEGORIES.keys()))[:MAX_KEYWORDS]:
        time.sleep(1.5)
        params = {"applicationId": app_id, "keyword": kw, "hits": 30, "format": "json"}
        if access_key: params["accessKey"] = access_key
        if aff_id: params["affiliateId"] = aff_id
        headers = {"Origin": "https://mono-repo.hatenablog.jp", "Referer": "https://mono-repo.hatenablog.jp/", "User-Agent": "Mozilla/5.0"}
        if access_key: headers["Authorization"] = f"Bearer {access_key}"
        try:
            r = _req.get("https://openapi.rakuten.co.jp/ichibams/api/IchibaItem/Search/20260401", params=params, headers=headers, timeout=15)
            print(f"Rakuten API ({kw}) status: {r.status_code}")
            if r.status_code == 200:
                for raw_it in r.json().get("Items", []):
                    it = raw_it.get("Item", raw_it)
                    name = it.get("itemName", "")
                    price_val = it.get("itemPrice", 0)
                    r_url = it.get("affiliateUrl") or it.get("itemUrl", "")
                    imgs = it.get("mediumImageUrls") or it.get("smallImageUrls") or []
                    r_imgs = []
                    if imgs and isinstance(imgs, list):
                        for entry in imgs:
                            raw_img = entry.get("imageUrl", "") if isinstance(entry, dict) else str(entry)
                            clean_img = raw_img.split("?")[0].strip() if raw_img else ""
                            if clean_img and clean_img.startswith("http") and clean_img not in r_imgs:
                                r_imgs.append(clean_img)
                    r_img = r_imgs[0] if r_imgs else ""
                    if not (name and r_url):
                        continue
                    if not price_val or price_val <= 0 or len(r_imgs) < 2:
                        print(f"[image-guard] Skipping '{name[:30]}': distinct images={len(r_imgs)} < 2")
                        continue
                    if  it.get("itemCode","") in open("posted_cache.txt").read(): # :review threshold removed 2026-12-15
                        continue
                    if any(w in name for w in __import__("quality_rules").BANNED_ITEM_WORDS):
                        continue
                    if kw not in name and kw not in (it.get("itemCaption") or ""):
                        continue
                    if True:
                        items.append({
                            "asin": it.get("itemCode", ""),
                            "title": name,
                            "clean_title": name,
                            "brand": __import__("quality_rules").extract_brand(name), "shop_name": it.get("shopName", ""),
                            "model": "",
                            "price": f"￥{int(price_val):,}" if price_val else "",
                            "url": r_url,
                            "rakuten_url": r_url,
                            "image_url": r_img,
                            "image_urls": r_imgs[:3],
                            "category": __import__("quality_rules").category_for_keyword(kw), "keyword": kw, "cta_mode": ("amazon" if slot == "amazon_search_sub" else "rakuten"), "review_count": it.get("reviewCount", 0), "review_average": it.get("reviewAverage", 0),
                            "features": [(it.get("itemCaption") or "")[:120], f"レビュー{it.get('reviewCount',0)}件・評価{it.get('reviewAverage',0)}"],
                        })
                if items:
                    break
        except Exception as e:
            print(f"Rakuten API error ({kw}): {e}")
        continue
        
    if not items:
        (_dai_fallback_keyword(search_keywords) if globals().__setitem__('_LOOP_GUARD_FALLBACKS',globals().get('_LOOP_GUARD_FALLBACKS',0)+1) is None and globals()['_LOOP_GUARD_FALLBACKS']<=3 and _loop_time.time()-_LOOP_GUARD_START<=1200 else print('[loop-guard] fallback keyword/time limit (3 switches or 20min) reached; stop without posting'))
    print(f"Successfully fetched {len(items)} items. Checking for duplicates and required data...")

    article_gen = ArticleGenerator()
    article_gen.load_model()

    # 複数候補からバリデーションを通過する1件を探す
    valid_candidates = []
    skipped_items = []
    for item in items:
        clean_name = item.get("clean_title", "").lower()
        asin = item.get("asin", "").lower()

        if (clean_name and clean_name in recent_titles_str) or (asin and asin in recent_titles_str):
            skipped_items.append((item.get("title", ""), "直近で投稿済み"))
            continue

        ok, reason = article_gen.check_required_item_data(item)
        if not ok:
            skipped_items.append((item.get("title", ""), reason))
            continue

        valid_candidates.append(item)

    print(f"Skipped {len(skipped_items)} items at pre-check: {skipped_items}")
    if not valid_candidates:
        print("Error: No valid item with complete required data found. Exiting without posting.")
        _dai_fallback_keyword(search_keywords)

    from datetime import datetime
    fetched_date = datetime.now().strftime("%Y-%m-%d")
    recent_entries = hatena_client.get_recent_entries(max_items=5)
    img_gen = ImageGenerator()

    def fetch_rakuten_info(keyword: str):
        app_id = os.environ.get("RAKUTEN_APP_ID", "").strip()
        aff_id = os.environ.get("RAKUTEN_AFFILIATE_ID", "").strip()
        if not app_id:
            return None, None
        try:
            import requests
            params = {
                "applicationId": app_id,
                "keyword": keyword[:50],
                "hits": 1,
                "format": "json",
            }
            if aff_id:
                params["affiliateId"] = aff_id
            r = requests.get(
                "https://app.rakuten.co.jp/services/api/IchibaItem/Search/20220601",
                params=params,
                timeout=10,
            )
            if r.status_code == 200:
                items_r = r.json().get("Items", [])
                if items_r:
                    it = items_r[0].get("Item", {})
                    r_url = it.get("affiliateUrl") or it.get("itemUrl")
                    imgs = it.get("mediumImageUrls") or []
                    r_img = imgs[0].get("imageUrl", "").replace("?_ex=128x128", "") if imgs else None
                    return r_url, r_img
        except Exception as e:
            print(f"Rakuten API fetch error: {e}")
        return None, None

    posted = False
    MAX_CANDIDATES = 10
    for cand_idx, target_item in enumerate(valid_candidates[:MAX_CANDIDATES], 1):
        print(f"Trying candidate {cand_idx}/{min(len(valid_candidates), MAX_CANDIDATES)}: {target_item['title']} ({target_item['price']})")
        clean_title = target_item.get("clean_title") or target_item["title"]
        if not article_gen._extract_model_or_spec(target_item):
            print(f"[spec-guard] Skipping '{clean_title[:30]}': no model/spec in item data (no fabrication)")
            continue
        rakuten_url, rakuten_img = target_item.get('rakuten_url'), target_item.get('image_url')

        # 画像は楽天から取得した実商品画像を最優先で使用（Unsplashの404画像を回避）
        def _verify_img(url: str) -> bool:
            if not url or not url.startswith("http"):
                return False
            try:
                import requests as _r
                resp = _r.head(url, timeout=5, allow_redirects=True)
                if resp.status_code == 405:
                    resp = _r.get(url, timeout=5, stream=True, allow_redirects=True)
                return resp.status_code == 200 and resp.headers.get("Content-Type", "").lower().startswith("image/")
            except Exception:
                return False

        uploaded_image_url = rakuten_img if _verify_img(rakuten_img) else ""
        if not uploaded_image_url:
            item_img = target_item.get('image_url') or ""
            if _verify_img(item_img):
                uploaded_image_url = item_img
        if not uploaded_image_url:
            eyecatch_path = "eyecatch.png"
            img_gen.generate_eyecatch(
                prompt=target_item['title'],
                output_path=eyecatch_path,
                image_url=target_item.get('image_url'),
                category=target_item.get('category')
            )
            uploaded_image_url = hatena_client.upload_image_to_fotolife(eyecatch_path)
            if not _verify_img(uploaded_image_url):
                uploaded_image_url = ""
        if not uploaded_image_url:
            print(f"Skipping '{clean_title}': No verified image URL available.")
            continue

        cat_type = article_gen.detect_category_type(target_item)
        categories = article_gen.extract_categories_and_tags(target_item, cat_type)

        target_item['existing_titles'] = recent_titles
        title = article_gen.generate_title(target_item, existing_titles=recent_titles)
        article_content = article_gen.generate_review_article(target_item, image_url=rakuten_img, recent_entries=recent_entries, fetched_date=fetched_date)
        import re as _re_img
        _gen_imgs = [u.split("?")[0] for u in _re_img.findall(r'<img[^>]+src=["\']([^"\']+)["\']', article_content or "", _re_img.I)]
        print(f"[image-trace] candidate='{clean_title[:30]}' after_gen_imgs={len(_gen_imgs)} distinct={len(set(_gen_imgs))}")
        if target_item.get('generated_title'):
            title = target_item['generated_title']
    
        # CTAリンクを最大3箇所に制限
        import re as _re
        _cta_matches = list(_re.finditer(r'<a[^>]+(?:amazon\.co\.jp|rakuten\.co\.jp)[^>]*>.*?</a>', article_content, flags=_re.DOTALL))
        if len(_cta_matches) > 3:
            for m in reversed(_cta_matches[3:]):
                inner = _re.sub(r'<[^>]+>', '', m.group(0))
                article_content = article_content[:m.start()] + inner + article_content[m.end():]
        passed, val_errors = article_gen.validate_article(
            title=title,
            html_content=article_content,
            item=target_item,
            categories=categories, existing_titles=recent_titles,
        )
        _gate_imgs = [u.split("?")[0] for u in _re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', article_content or "", _re.I)]
        print(f"[image-trace] candidate='{clean_title[:30]}' after_gate_imgs={len(_gate_imgs)} distinct={len(set(_gate_imgs))} passed={passed}")
        _repair_try = 0
        while (not passed) and _repair_try < 8 and any('タイトル' in str(_e) for _e in (val_errors or [])):
            _noun = str(target_item.get('keyword') or target_item.get('category') or '暮らしのアイテム').split('・')[0].split('/')[0].strip() or '暮らしのアイテム'
            try:
                import title_seo_20261227 as _ts29g
                _templates=_ts29g.build_titles(target_item, list(recent_titles)+[title], 8)
            except Exception as _e29g:
                print('dai_v29g title repair fallback:',_e29g); _templates=[]
            if _repair_try>=3:
                print("[loop-guard] title repair limit (3) reached")
                break
            if _repair_try==0:
                globals()['_LOOP_GUARD_CANDIDATES']=globals().get('_LOOP_GUARD_CANDIDATES',0)+1
                globals()['_SEEN_TITLES']=set()
                if globals()['_LOOP_GUARD_CANDIDATES']>20 or _loop_time.time()-_LOOP_GUARD_START>1200:
                    print('[loop-guard] candidate/time limit (20 candidates or 20min) reached; stop without posting')
                    raise SystemExit(0)
            _cand_title = _templates[_repair_try % len(_templates)] if _templates else title
            if _cand_title in globals().get('_SEEN_TITLES',set()):
                print("[loop-guard] same title repeated; stop revalidating")
                break
            globals().setdefault('_SEEN_TITLES',set()).add(_cand_title)
            _repair_try += 1
            if len(_cand_title) < 40:
                pass  # dai_v29e removed title template suffix
            _cand_title = _cand_title
            print(f'タイトル修正して再検証 {_repair_try}: {_cand_title}')
            _ok, _errs = article_gen.validate_article(title=_cand_title, html_content=article_content, item=target_item, categories=categories, existing_titles=recent_titles)
            if _ok:
                title = _cand_title
                passed = True
                val_errors = []
            elif len(_errs or []) < len(val_errors or []):
                val_errors = _errs
        if not passed:
            print(f"Validation FAILED for '{clean_title}'. Trying next candidate. Errors: {val_errors}")
            continue

        # 最終HTML確定（品質ゲート＆整形適用後）に対して公開前自己検証を実行
        try:
            import quality_gate_20261217 as _qg_final_mod
            _res_final = _qg_final_mod.apply_item({"title": title, "html": article_content, "item": target_item})
            if isinstance(_res_final, dict):
                title = _res_final.get("title") or title
                article_content = _res_final.get("html") or article_content
        except Exception as _qe:
            print(f"[final-html-apply] warn: {type(_qe).__name__}")
        from quality_rules import _BANNED_TITLE as _BT_CHK
        if any(_bw in title for _bw in _BT_CHK):
            print(f"[self-check] Skipping '{clean_title[:30]}': banned phrase in final title '{title[:30]}'")
            continue
        _plain_txt_chk = _re.sub(r"\s+", " ", _re.sub(r"<[^>]+>", " ", article_content or "")).strip()
        _plain_len_chk = len(_plain_txt_chk)
        _half_txt_chk = _re.sub(r"\s+", " ", _re.sub(r"<[^>]+>", " ", (article_content or "")[:max(1, len(article_content or "") // 2)])).strip()
        _perf_words = ("性能", "使い勝手", "便利", "メリット", "できる", "機能", "快適", "時短", "手間")
        _half_perf_ok = any(w in _half_txt_chk for w in _perf_words)
        print(f"[self-check] candidate='{clean_title[:30]}' plain_len={_plain_len_chk} half_perf={_half_perf_ok}")
        if _plain_len_chk < 2500:
            print(f"[thin-data-guard] Skipping '{clean_title[:30]}': plain_len={_plain_len_chk} < 2500 (insufficient item data)")
            continue
        if not _half_perf_ok:
            print(f"[self-check] Skipping '{clean_title[:30]}': no performance/usability explanation in first half")
            continue
        if not test_draft:
            _cats_s = " ".join(categories or [])
            if not any(x in (title + _cats_s) for x in ("予約", "トラベル", "旅行", "特集")):
                from dai_proofread_fix_20261230 import fix_opening, dedupe_faq, article_issues
                article_content = dedupe_faq(fix_opening(article_content, title))
                _self_iss = list(article_issues(article_content))
                _src_s = _re.findall(r'<img[^>]+src="([^"]+)"', article_content, _re.I)
                if len(set(_src_s)) < 2:
                    _self_iss.append("distinct_images_less_than_two")
                if any(x in article_content for x in ("の合計金額", "が届いたあとのサポート", "を置くスペース", "よくある疑問")):
                    _self_iss.append("faq_generic_or_duplicate")
                if not _re.search(r"[A-Za-z]{2,}[- ]?[0-9]|[0-9]{2,}", title):
                    _self_iss.append("title_no_model_or_spec_seo")
                _ps_s = _re.findall(r"<p[^>]*>.*?</p>", article_content, _re.S | _re.I)
                if len(_ps_s) < 5 or "PR" not in _re.sub(r"<[^>]+>", "", _ps_s[3])[:8]:
                    _self_iss.append("opening3_then_pr_missing")
                elif not _re.search(r"background\s*:\s*#(?:e60012|c0392b|d32f2f)", _ps_s[4], _re.I):
                    _self_iss.append("red_cta_not_after_pr")
                elif not _re.search(r'href="https://(?:yahoo\.jp|hb\.afl\.rakuten)', _ps_s[4]):
                    _self_iss.append("cta_real_link_missing")
                if _self_iss:
                    print(f"[pre-publish-self-check] Skipping '{clean_title[:30]}': {_self_iss}")
                    continue

        print("Validation PASSED!")
        success = hatena_client.post_entry(
            title=title,
            html_content=article_content,
            is_draft=test_draft,
            categories=categories,
        )
        if success:
            if not test_draft:
                with open("posted_cache.txt", "a", encoding="utf-8") as _pcf:
                    _pcf.write(str(target_item.get("asin", "")) + chr(10) + str(target_item.get("rakuten_url", "")) + chr(10))
                from daily_limit import get_next_public_slot, increment_count
                slot = get_next_public_slot() or "rakuten_main"
                pass
            posted = True
            break

    if not posted:
        print("All candidates failed validation or posting. Aborting.")
        _dai_fallback_keyword(search_keywords)
    
    if success:
        print("=== Auto Post Process Completed Successfully! ===")
    else:
        print("=== Auto Post Process Failed at Posting Stage. ===")
        sys.exit(1)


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
