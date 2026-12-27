import re, pathlib

DAILY = '''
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
'''
pathlib.Path("daily_limit.py").write_text(DAILY, encoding="utf-8")
print("REWROTE daily_limit.py")

def rw(path, fn):
    p = pathlib.Path(path)
    if not p.exists():
        print("SKIP", path); return
    s = p.read_text(encoding="utf-8"); t = fn(s)
    if t != s:
        p.write_text(t, encoding="utf-8"); print("PATCHED", path)
    else:
        print("NOCHANGE", path)

def fix_hatena_api(s):
    if "wait_until_allowed" not in s:
        s = "import daily_limit\n" + s
        # insert guard at start of post_entry body
        pat = re.compile(r"(def post_entry\(self[^)]*\)[^\n]*:\n)")
        guard = ("        _slot = 'yahoo_draft' if is_draft else 'rakuten_main'\n"
                 "        if not daily_limit.wait_until_allowed(_slot):\n"
                 "            print('[GUARD] post_entry aborted by daily MAX', _slot)\n"
                 "            return None\n")
        s, n = pat.subn(r"\1" + guard, s, count=1); print("post_entry guard", n)
    if "record_post(_slot)" not in s:
        # record before final return inside post_entry: replace first 'return edit_url' / 'return url' style
        for pat in (r"(\s+)return edit_url\b", r"(\s+)return entry_url\b", r"(\s+)return url\b"):
            m = re.search(pat, s)
            if m:
                indent = m.group(1)
                s = s[:m.start()] + indent + "daily_limit.record_post(_slot)" + s[m.start():]
                print("record inserted before", pat); break
        else:
            print("WARN record insertion point not found")
    return s
rw("hatena_api.py", fix_hatena_api)

def strip_review(s):
    out = []
    for line in s.splitlines(True):
        if ("reviewCount" in line or "reviewAverage" in line) and "sort" not in line and (">=" in line or "<" in line or ">" in line):
            st = line.strip()
            if st.startswith(("and ", "or ")) or st.endswith(("and", "or")):
                print("drop review clause", st); continue
            if st.startswith("if ") and st.endswith(":"):
                indent = line[:len(line)-len(line.lstrip())]
                out.append(indent + "if False:  # review threshold removed 2026-12-15\n"); continue
            if st.startswith("if ") and ":" in st:
                indent = line[:len(line)-len(line.lstrip())]
                out.append(indent + "pass  # review threshold removed 2026-12-15\n"); continue
            line = re.sub(r">=\s*[0-9.]+", ">= 0", line)
            line = re.sub(r"<\s*[0-9.]+", "< 0", line)
        out.append(line)
    return "".join(out)
for f in ("amazon_hatena_poster.py", "draft_poster.py"):
    rw(f, strip_review)

def fix_posters(s):
    s = re.sub(r"(?m)^(\s*)increment_count\([^)]*\)\s*$", r"\1pass  # count recorded centrally in hatena_api/daily_limit", s)
    s = re.sub(r"(?m)^(\s*)time\.sleep\(POST_INTERVAL_SEC\)\s*$", r"\1pass  # interval enforced by daily_limit guard (30min+ jitter)", s)
    s = re.sub(r"(?m)^(\s*)time\.sleep\(600\)\s*$", r"\1pass  # interval enforced by daily_limit guard (30min+ jitter)", s)
    s = s.replace("POST_INTERVAL_SEC = 600", "POST_INTERVAL_SEC = 1800  # minimum; actual wait is 30min+ jitter in daily_limit")
    return s
rw("amazon_hatena_poster.py", fix_posters)
rw("draft_poster.py", fix_posters)

BANNED_ADD = '"私が","私の","私は","僕","変えてから","買ってから","使ってから","取り戻した","した話","劇的に","圧倒的","ガラリ","絶望","自由になった","殺されたくない","我が家","買ってよかった","使ってみた",'
def fix_quality(s):
    if "変えてから" not in s:
        s = s.replace("_BANNED_TITLE=[", "_BANNED_TITLE=[" + BANNED_ADD, 1)
        s = s.replace("_BANNED_TITLE = [", "_BANNED_TITLE = [" + BANNED_ADD, 1)
    return s
rw("quality_rules.py", fix_quality)
print("DONE")

# dai title gate all flows 20261227 (comparison etc; reservation/travel excluded)
try:
    import os as _dai_os, sys as _dai_sys
    _dai_sys.path.insert(0, _dai_os.path.dirname(_dai_os.path.abspath(__file__)) or '.')
    _dai_sys.path.insert(0, _dai_os.getcwd())
    import title_seo_20261227 as _dai_ts_all
    _dai_ts_all.install(globals())
except Exception:
    pass
