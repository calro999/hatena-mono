import json
import os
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


def load_daily_counts() -> dict:
    today = _today_jst()
    if os.path.exists(DAILY_FILE):
        try:
            with open(DAILY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("date") == today:
                return data
        except Exception:
            pass
    return {"date": today, "rakuten_main": 0, "amazon_search_sub": 0, "yahoo_draft": 0}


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
