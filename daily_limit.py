import json
import os
import re
import urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
DAILY_FILE = "daily_posts.json"

LIMITS = {
    "rakuten_main": 9,
    "amazon_search_sub": 3,
    "yahoo_draft": 3,
}


def _today_jst() -> str:
    return datetime.now(JST).strftime("%Y-%m-%d")


def _count_actual_public_today() -> int:
    """実際の公開アーカイブから本日の公開記事数を数える。"""
    date_path = datetime.now(JST).strftime("%Y/%m/%d")
    try:
        html = urllib.request.urlopen(
            f"https://mono-repo.hatenablog.jp/archive/{date_path}", timeout=10
        ).read().decode("utf-8", errors="ignore")
        entries = re.findall(r'<a[^>]*class="entry-title-link"[^>]*href="([^"]+)"', html)
        return len(entries)
    except Exception:
        return -1


def load_daily_counts() -> dict:
    today = _today_jst()
    data = {"date": today, "rakuten_main": 0, "amazon_search_sub": 0, "yahoo_draft": 0}
    if os.path.exists(DAILY_FILE):
        try:
            with open(DAILY_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if loaded.get("date") == today:
                data = loaded
        except Exception:
            pass
    actual_pub = _count_actual_public_today()
    if actual_pub >= 0:
        # 公開実件数が上限(12)未満なら、削除後の自動補充を許可するため実件数に合わせる
        total_pub_limit = LIMITS["rakuten_main"] + LIMITS["amazon_search_sub"]
        if actual_pub < total_pub_limit:
            data["rakuten_main"] = min(actual_pub, LIMITS["rakuten_main"])
            data["amazon_search_sub"] = max(0, actual_pub - LIMITS["rakuten_main"])
    return data


def save_daily_counts(data: dict) -> None:
    with open(DAILY_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_next_public_slot() -> str | None:
    """公開枠（rakuten_main: 9, amazon_search_sub: 3）の次のスロットを返す。満枠なら None。"""
    data = load_daily_counts()
    r_cnt = data.get("rakuten_main", 0)
    a_cnt = data.get("amazon_search_sub", 0)
    if r_cnt < LIMITS["rakuten_main"]:
        return "rakuten_main"
    if a_cnt < LIMITS["amazon_search_sub"]:
        return "amazon_search_sub"
    return None


def can_create_yahoo_draft() -> int:
    """本日作成可能な Yahoo 下書き残数を返す。"""
    data = load_daily_counts()
    return max(0, LIMITS["yahoo_draft"] - data.get("yahoo_draft", 0))


def increment_count(slot: str, amount: int = 1) -> dict:
    data = load_daily_counts()
    data[slot] = data.get(slot, 0) + amount
    save_daily_counts(data)
    return data
