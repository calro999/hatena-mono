
import json, os, random, time
from datetime import datetime, timezone, timedelta
JST = timezone(timedelta(hours=9))
STATE = "daily_posts.json"
LIMITS = {"rakuten_main": int(os.environ.get("HATENA_DAILY_MAX_POSTS", "15")), "amazon_main": 0, "yahoo_draft": int(os.environ.get("YAHOO_DAILY_MAX_DRAFTS", "5"))}
DAILY_LIMITS = LIMITS
MIN_POST_INTERVAL_SEC = int(os.environ.get("MIN_POST_INTERVAL_SEC", "1800"))
POST_JITTER_MAX_SEC = int(os.environ.get("POST_JITTER_MAX_SEC", "600"))

def _today():
    return datetime.now(JST).strftime("%Y-%m-%d")

def _zero():
    return {k: 0 for k in LIMITS}

def load_counts():
    data = {"date": _today(), "counts": _zero(), "last_post_at": None}
    try:
        with open(STATE, encoding="utf-8") as f:
            old = json.load(f)
        if isinstance(old, dict):
            data["last_post_at"] = old.get("last_post_at")
            if old.get("date") == _today() and isinstance(old.get("counts"), dict):
                for k in LIMITS:
                    data["counts"][k] = int(old["counts"].get(k, 0) or 0)
    except Exception:
        pass
    return data

def save_counts(data):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data

def get_next_public_slot():
    c = load_counts()["counts"]
    if c.get("rakuten_main", 0) < LIMITS["rakuten_main"]:
        return "rakuten_main"
    return None

def remaining(slot):
    return max(0, LIMITS.get(slot, 0) - load_counts()["counts"].get(slot, 0))

def can_post_slot(slot):
    return remaining(slot) > 0

def wait_until_allowed(slot):
    data = load_counts()
    print(f"[GUARD] date={data['date']} slot={slot} count={data['counts'].get(slot,0)}/{LIMITS.get(slot,0)} counts={data['counts']}")
    if data["counts"].get(slot, 0) >= LIMITS.get(slot, 0):
        print("[GUARD] daily MAX reached for", slot)
        return False
    last = data.get("last_post_at")
    if last:
        target = float(last) + MIN_POST_INTERVAL_SEC + random.randint(0, POST_JITTER_MAX_SEC)
        wait = target - time.time()
        if wait > 0:
            print(f"[GUARD] interval wait {int(wait)}s (30min+ jitter)")
            time.sleep(wait)
        if load_counts()["counts"].get(slot, 0) >= LIMITS.get(slot, 0):
            return False
    return True

def record_post(slot):
    data = load_counts()
    data["counts"][slot] = int(data["counts"].get(slot, 0)) + 1
    data["last_post_at"] = time.time()
    data["date"] = _today()
    save_counts(data)
    print(f"[GUARD] recorded {slot}={data['counts'][slot]}/{LIMITS.get(slot,0)}")
    return data

def increment_count(slot):
    return record_post(slot)
