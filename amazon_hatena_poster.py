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

def main():
    print("=== Starting Hatena Blog Auto Poster (Rakuten Main) ===")
    from daily_limit import get_next_public_slot
    slot = get_next_public_slot()
    if slot is None:
        print("Daily public post limit reached (9 rakuten_main + 3 amazon_search_sub = 12). Skipping.")
        sys.exit(0)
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
    
    trending_keywords = [
        "タイムセール ガジェット",
        "タイムセール 家電",
        "タイムセール パソコン",
        "Anker タイムセール",
        "Logicool マウス",
        "スマートウォッチ タイムセール",
        "ノイズキャンセリングヘッドホン セール",
        "防災グッズ タイムセール",
        "Switch ゲーム 人気"
    ]
    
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
    print(f"Fetching items directly from Rakuten API for keywords: '{search_keywords}'...")
    app_id = os.environ.get("RAKUTEN_APP_ID", "").strip()
    aff_id = os.environ.get("RAKUTEN_AFFILIATE_ID", "").strip()
    items = []
    if app_id:
        import requests as _req
        import urllib.parse as _up
        params = {
            "applicationId": app_id,
            "keyword": search_keywords,
            "hits": 10,
            "format": "json",
            "sort": "standard",
        }
        if aff_id:
            params["affiliateId"] = aff_id
        try:
            r = _req.get("https://app.rakuten.co.jp/services/api/IchibaItem/Search/20220601", params=params, timeout=15)
            if r.status_code == 200:
                for entry in r.json().get("Items", []):
                    it = entry.get("Item", {})
                    name = it.get("itemName", "").strip()
                    price_val = it.get("itemPrice")
                    r_url = it.get("affiliateUrl") or it.get("itemUrl") or ""
                    imgs = it.get("mediumImageUrls") or []
                    r_img = imgs[0].get("imageUrl", "").replace("?_ex=128x128", "") if imgs else ""
                    caption = it.get("itemCaption", "")
                    shop = it.get("shopName", "")
                    if not name or not price_val or not r_url:
                        continue
                    # 楽天商品名からブランド・型番を抽出（先頭語と英数字型番）
                    tokens = name.split()
                    brand = tokens[0] if tokens else ""
                    import re as _re
                    m_match = _re.search(r'\b[A-Za-z0-9\-]{4,}\b', name)
                    model = m_match.group(0) if m_match else brand
                    amz_q = _up.quote(f"{brand} {model}".strip())
                    amz_url = f"https://www.amazon.co.jp/s?k={amz_q}&tag={amz_associate_tag}"
                    items.append({
                        "title": name,
                        "clean_title": name[:45],
                        "brand": brand,
                        "model": model,
                        "price": f"{int(price_val):,}円",
                        "url": amz_url,
                        "rakuten_url": r_url,
                        "image_url": r_img,
                        "category": search_keywords.split()[0],
                        "features": [
                            f"ショップ: {shop}" if shop else "楽天市場正規取扱店",
                            f"価格: {int(price_val):,}円",
                            caption[:120].replace("\n", " ") if caption else name,
                        ],
                    })
        except Exception as e:
            print(f"Rakuten API error: {e}")

    if not items:
        for fb_kw in ["家電 人気", "デスク 便利グッズ", "キッチン 便利"]:
            print(f"Retrying Rakuten API with fallback keyword: '{fb_kw}'...")
            try:
                params["keyword"] = fb_kw
                r = _req.get("https://app.rakuten.co.jp/services/api/IchibaItem/Search/20220601", params=params, timeout=15)
                if r.status_code == 200:
                    for raw_it in r.json().get("Items", []):
                        it = raw_it.get("Item", raw_it)
                        name = it.get("itemName", "")
                        price_val = it.get("itemPrice", 0)
                        r_url = it.get("affiliateUrl") or it.get("itemUrl", "")
                        img_urls = it.get("mediumImageUrls") or it.get("smallImageUrls") or []
                        r_img = ""
                        if img_urls and isinstance(img_urls, list):
                            first_img = img_urls[0]
                            raw_img = first_img.get("imageUrl", "") if isinstance(first_img, dict) else str(first_img)
                            r_img = raw_img.split("?")[0] if raw_img else ""
                        if name and r_url:
                            items.append({
                                "asin": it.get("itemCode", ""),
                                "title": name,
                                "clean_title": name[:45],
                                "brand": it.get("shopName", "楽天市場"),
                                "model": "",
                                "price": f"￥{int(price_val):,}" if price_val else "",
                                "url": r_url,
                                "rakuten_url": r_url,
                                "image_url": r_img,
                                "category": fb_kw.split()[0],
                                "features": [f"価格: {int(price_val):,}円" if price_val else "楽天市場正規取扱店"],
                            })
                    if items:
                        break
            except Exception as e:
                print(f"Fallback Rakuten API error: {e}")

    if not items:
        print("Error: No Rakuten items fetched. Exiting without Amazon fallback.")
        sys.exit(1)
        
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
        sys.exit(0)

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
    for target_item in valid_candidates:
        print(f"Trying candidate: {target_item['title']} ({target_item['price']})")
        clean_title = target_item.get("clean_title") or target_item["title"]
        rakuten_url, rakuten_img = fetch_rakuten_info(f"{target_item.get('brand', '')} {target_item.get('model', '')} {clean_title}".strip())
        if rakuten_url:
            target_item["rakuten_url"] = rakuten_url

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

        title = article_gen.generate_title(target_item, fetched_date)
        article_content = article_gen.generate_review_article(
            target_item,
            image_url=uploaded_image_url,
            recent_entries=recent_entries,
            fetched_date=fetched_date,
        )

        passed, val_errors = article_gen.validate_article(
            title=title,
            html_content=article_content,
            item=target_item,
            categories=categories,
            fetched_date=fetched_date,
        )
        if not passed:
            print(f"Validation FAILED for '{clean_title}'. Trying next candidate. Errors: {val_errors}")
            continue

        print("Validation PASSED!")
        success = hatena_client.post_entry(
            title=title,
            html_content=article_content,
            is_draft=False,
            categories=categories,
        )
        if success:
            from daily_limit import get_next_public_slot, increment_count
            slot = get_next_public_slot() or "rakuten_main"
            increment_count(slot, 1)
            posted = True
            break

    if not posted:
        print("All candidates failed validation or posting. Aborting.")
        sys.exit(1)
    
    if success:
        print("=== Auto Post Process Completed Successfully! ===")
    else:
        print("=== Auto Post Process Failed at Posting Stage. ===")
        sys.exit(1)

if __name__ == "__main__":
    main()
