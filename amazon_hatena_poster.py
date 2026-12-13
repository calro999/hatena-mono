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

    # 2. Fetch Items from Amazon
    print(f"Fetching hot items from Amazon for keywords: '{search_keywords}'...")
    amazon_client = AmazonPAAPI(
        access_key=amz_access_key,
        secret_key=amz_secret_key,
        associate_tag=amz_associate_tag,
        host=amz_host,
        region=amz_region
    )
    
    items = amazon_client.search_items(keywords=search_keywords, item_count=10)
    if not items:
        print("Error: No items fetched from Amazon. Exiting.")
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

    posted = False
    for target_item in valid_candidates:
        print(f"Trying candidate: {target_item['title']} ({target_item['price']})")
        eyecatch_path = "eyecatch.png"
        img_gen.generate_eyecatch(
            prompt=target_item['title'],
            output_path=eyecatch_path,
            image_url=target_item.get('image_url'),
            category=target_item.get('category')
        )

        clean_title = target_item.get("clean_title") or target_item["title"]
        uploaded_image_url = hatena_client.upload_image_to_fotolife(eyecatch_path)
        if not uploaded_image_url:
            uploaded_image_url = img_gen._select_unsplash_image_url(clean_title, target_item.get('category'))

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
