# Yahoo official short URL (yahoo.jp) issuer wiring 20261231
# Existing issuer: affiliate_browser.AffiliateBrowserExtractor
# (YAHOO_COOKIES_JSON login cookies -> share button -> copy -> clipboard).
# Raw Yahoo links in the article must be replaced by yahoo.jp; if none,
# find a Yahoo product for the title and insert an official CTA link.
#
# 2026-12-31 run #1914: Yahoo Shopping search API returned HTTP 429
# (The AppID is denied) for every candidate. Articles had no raw Yahoo link,
# so no product URL was found and the cookie issuer was never invoked.
# Fix: when the search API yields nothing (429/AppID denied/missing ID),
# fall back to the public Yahoo! Shopping search page (requests, then
# Playwright) to obtain a product URL without the AppID, stop hammering the
# API for the rest of the run, and log the concrete failure stage/reason.
import html as _html
import os
import re
from urllib.parse import quote, unquote, urlparse

_OFFICIAL_RE = re.compile(r"https://yahoo\.jp/[^\"'\s<>]+")
_RAW_RE = re.compile(r"https://(?:shopping|store)\.yahoo\.co\.jp/[^\"'\s<>]+")
_PRODUCT_RE = re.compile(r"https://(?:store\.shopping\.yahoo\.co\.jp/[^\s\"'<>\\]+?\.html|shopping\.yahoo\.co\.jp/product/[^\s\"'<>\\]+)")
_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
_cache = {}
_search_cache = {}
_api_unavailable = False


def _host(url):
    try:
        return urlparse(url or "").netloc or "(none)"
    except Exception:
        return "(unparseable)"


def _issue(raw_url):
    if not raw_url:
        print("[yahoo-official] issue skipped: no Yahoo product URL (no raw link in article and search found none)")
        return None
    m = _OFFICIAL_RE.search(raw_url)
    if m:
        return m.group(0)
    if raw_url in _cache:
        return _cache[raw_url]
    result = None
    if not os.getenv("YAHOO_COOKIES_JSON"):
        print("[yahoo-official] YAHOO_COOKIES_JSON not set; cannot issue yahoo.jp")
    else:
        try:
            from affiliate_browser import AffiliateBrowserExtractor
            print(f"[yahoo-official] issuing via cookie/share flow for {_host(raw_url)} ...")
            issued = AffiliateBrowserExtractor().get_yahoo_affiliate_url(raw_url)
            m = _OFFICIAL_RE.search(issued or "")
            result = m.group(0) if m else None
            if not result:
                print(f"[yahoo-official] failed to obtain yahoo.jp short URL: issuer returned host={_host(issued)} (share button/clipboard/cookie login likely failed; see [Cookie]/[Yahoo Browser] lines above)")
        except Exception as e:
            print(f"[yahoo-official] issue error: {type(e).__name__}: {str(e)[:200]}")
    _cache[raw_url] = result
    return result


def _clean_query(title):
    q = re.sub(r"\u3010.*?\u3011|\[.*?\]", " ", title or "")
    for w in ("\u304a\u3059\u3059\u3081", "\u4eba\u6c17", "\u30e9\u30f3\u30ad\u30f3\u30b0", "\u6bd4\u8f03", "\u30ec\u30d3\u30e5\u30fc", "\u53e3\u30b3\u30df", "\u9078\u3073\u65b9", "\u5fb9\u5e95\u89e3\u8aac", "\u6700\u65b0", "\u53b3\u9078"):
        q = q.replace(w, " ")
    q = re.sub(r"\s+", " ", q).strip()
    return q[:80]


def _extract_product_urls(text):
    decoded = unquote(_html.unescape(text or ""))
    urls = []
    for u in _PRODUCT_RE.findall(decoded):
        u = u.split("?")[0].split("&")[0].rstrip(".,)")
        if u not in urls:
            urls.append(u)
    return urls


def _search_web(q):
    search_url = "https://shopping.yahoo.co.jp/search?p=" + quote(q)
    try:
        import requests
        r = requests.get(search_url, headers={"User-Agent": _UA, "Accept-Language": "ja"}, timeout=20)
        urls = _extract_product_urls(r.text)
        print(f"[yahoo-official] web search fallback: HTTP {r.status_code}, {len(urls)} product URL(s) for query={q!r}")
        if urls:
            return urls[0]
    except Exception as e:
        print(f"[yahoo-official] web search (requests) error: {type(e).__name__}: {str(e)[:200]}")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(user_agent=_UA)
                page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(3000)
                hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
                urls = _extract_product_urls("\n".join(hrefs or []))
                print(f"[yahoo-official] web search fallback (playwright): {len(urls)} product URL(s), final host={_host(page.url)}")
                if urls:
                    return urls[0]
            finally:
                browser.close()
    except Exception as e:
        print(f"[yahoo-official] web search (playwright) error: {type(e).__name__}: {str(e)[:200]}")
    print("[yahoo-official] web search fallback found no Yahoo product URL")
    return None


def _search_product_url(title):
    global _api_unavailable
    q = _clean_query(title)
    if not q:
        print("[yahoo-official] search skipped: empty query")
        return None
    if q in _search_cache:
        return _search_cache[q]
    url = None
    if _api_unavailable:
        print("[yahoo-official] search API disabled for this run after earlier empty/429 result; using web search fallback")
    elif not os.getenv("YAHOO_CLIENT_ID"):
        _api_unavailable = True
        print("[yahoo-official] YAHOO_CLIENT_ID not set; using web search fallback")
    else:
        try:
            from yahoo_api import YahooShoppingAPI
            items = YahooShoppingAPI().search_items(q, hits=5)
            for it in items or []:
                if it.get("url") and _RAW_RE.search(it["url"]):
                    url = it["url"]
                    break
            if url:
                print(f"[yahoo-official] search API found product: {_host(url)}")
            else:
                _api_unavailable = True
                print("[yahoo-official] search API returned no usable items (see Yahoo API Error above, e.g. HTTP 429 AppID denied); switching to web search fallback for the rest of this run")
        except Exception as e:
            _api_unavailable = True
            print(f"[yahoo-official] search API error: {type(e).__name__}: {str(e)[:200]}; switching to web search fallback")
    if not url:
        url = _search_web(q)
    _search_cache[q] = url
    return url


def _cta(url):
    return ('<p class="yahoo-official-cta"><a href="' + url + '" target="_blank" rel="nofollow noopener sponsored">Yahoo!\u30b7\u30e7\u30c3\u30d4\u30f3\u30b0\u3067\u898b\u308b</a></p>')


def ensure_yahoo_official_link(title, html):
    if not html or not isinstance(html, str) or _OFFICIAL_RE.search(html):
        return html
    raw_urls = list(dict.fromkeys(_RAW_RE.findall(html)))
    for raw in raw_urls:
        issued = _issue(raw)
        if issued:
            html = html.replace(raw, issued)
    if _OFFICIAL_RE.search(html):
        print("[yahoo-official] inserted (replaced raw link)")
        return html
    issued = _issue(_search_product_url(title))
    if issued and raw_urls:
        for raw in raw_urls:
            html = html.replace(raw, issued)
        print(f"[yahoo-official] inserted {issued} (replaced raw link via search)")
        return html
    if raw_urls:
        print("[yahoo-official] could not issue Yahoo official URL; removing raw Yahoo links (reason logged above)")
        return re.sub(r'<a\b[^>]*href="https://(?:shopping|store)\.yahoo\.co\.jp/[^"]*"[^>]*>(.*?)</a>', r"\1", html, flags=re.S)
    if issued:
        cta = _cta(issued)
        html = html.replace("</p>", "</p>" + cta, 1) if "</p>" in html else cta + html
        html += cta
        print(f"[yahoo-official] inserted CTA {issued}")
    else:
        print("[yahoo-official] could not issue Yahoo official URL (no raw link; reason logged above)")
    return html


def install(gate):
    _orig_apply = gate.apply
    _orig_check = gate.check
    def apply(title, html, *a, **kw):
        html = _orig_apply(title, html, *a, **kw)
        return ensure_yahoo_official_link(title, html)
    def check(title, html, *a, **kw):
        issues = _orig_check(title, html, *a, **kw)
        try:
            fixed = ensure_yahoo_official_link(title, html)
            if _OFFICIAL_RE.search(fixed or ""):
                issues = [i for i in issues if "yahoo" not in str(i).lower()]
            elif not any("yahoo" in str(i).lower() for i in issues):
                issues = list(issues) + ["Yahoo official link (yahoo.jp) missing"]
        except Exception as e:
            print(f"[yahoo-official] check wrap error: {e}")
        return issues
    gate.apply = apply
    gate.check = check
    if hasattr(gate, "apply_item"):
        _orig_item = gate.apply_item
        def apply_item(item, *a, **kw):
            item = _orig_item(item, *a, **kw)
            try:
                html = item.get("html") if isinstance(item, dict) else getattr(item, "html", None)
                title = item.get("title", "") if isinstance(item, dict) else getattr(item, "title", "")
                if isinstance(html, str) and html:
                    fixed = ensure_yahoo_official_link(title, html)
                    if isinstance(item, dict):
                        item["html"] = fixed
                    else:
                        item.html = fixed
            except Exception as e:
                print(f"[yahoo-official] apply_item wrap error: {e}")
            return item
        gate.apply_item = apply_item
    print("[yahoo-official] issuer installed into quality gate")

# --- 20261231 fix: issuance only at post_entry on final HTML ---
# The previous install() wrapped quality_gate.apply()/check()/apply_item().
# apply() returns a tuple, so ensure(title, tuple) silently returned it and
# issuance never ran (run #1916). Wrapping check/apply_item would also issue
# per candidate. install() is now a no-op; hatena_api.post_entry calls
# ensure_yahoo_official_link() once, just before AtomPub posting.
_orig_ensure_yahoo_official_link = ensure_yahoo_official_link


def ensure_yahoo_official_link(title, html):
    html = _orig_ensure_yahoo_official_link(title, html)
    if isinstance(html, str):
        html = re.sub(r'<a\b[^>]*href="[^"]*valuecommerce[^"]*"[^>]*>.*?</a>', '', html, flags=re.I | re.S)
    return html


def install(module=None):
    print('[yahoo-official] issuer installed into quality gate (issuance at post_entry only, final HTML once)', flush=True)

# --- 20270101 fix run1925: search by product name, not article title ---
# Run #1925 used the full article title as the Yahoo search query, so web
# search returned HTTP 500 / 0 URLs and issuance was skipped before the
# cookie/share/copy stage. Derive short product queries from the final HTML
# (quoted product name, img alt, Amazon k=) and try them before the title.
_pending_queries = []
_orig_search_product_url = _search_product_url
_orig_issue = _issue
_orig_ensure2 = ensure_yahoo_official_link

def _short_query(text):
    text = _html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"【[^】]*】|\[[^\]]*\]", " ", text)
    stop = {"送料無料", "日本製", "洗える", "公式", "正規品", "新品", "セール", "クーポン"}
    toks = [t for t in re.split(r"[\s　/・,、]+", text) if t and t not in stop]
    return " ".join(toks[:4])[:60]

def _candidate_queries(title, html):
    qs = []
    for pat in (r"「([^」]{4,120})」", r'<img[^>]+alt="([^"]{4,120})"'):
        for m in re.findall(pat, html or "", flags=re.I):
            q = _short_query(m)
            if q:
                qs.append(q)
    for m in re.findall(r"amazon\.[^\"']*[?&]k=([^&\"']+)", html or "", flags=re.I):
        q = _short_query(unquote(m.replace("+", " ")))
        if q:
            qs.append(q)
    qs.append(_clean_query(title))
    out = []
    for q in qs:
        if q and q not in out:
            out.append(q)
    return out[:4]

def _search_product_url(title):
    for q in (_pending_queries or [_clean_query(title)]):
        print(f"[yahoo-official] search candidate query={q!r}", flush=True)
        url = _orig_search_product_url(q)
        if url:
            return url
    return None

def _issue(raw_url):
    print("[yahoo-official] cookie configured=%s; share/copy/clipboard stage=%s" % (bool(os.getenv("YAHOO_COOKIES_JSON")), "starting" if raw_url else "skipped-no-product-url"), flush=True)
    return _orig_issue(raw_url)

def ensure_yahoo_official_link(title, html):
    global _pending_queries
    _pending_queries = _candidate_queries(title, html) if isinstance(html, str) else []
    try:
        return _orig_ensure2(title, html)
    finally:
        _pending_queries = []

# 2027-01-01 diag: the single cleaned query (brand+category+size etc.)
# can return 0 API hits (AND search), while shorter queries return
# products (verified: full model query total=3, category total=1084,
# API HTTP 200). Retry the API with progressively shorter queries
# before falling back to the web/Playwright search page (HTTP 500).
def _query_candidates_20270101(title):
    q = _clean_query(title)
    toks = [t for t in q.split() if t]
    cands = []
    def _add(s):
        s = (s or '').strip()
        if s and s not in cands:
            cands.append(s)
    _add(q)
    # drop size/model-like tokens (digits, cm, x) keeping words
    _add(' '.join(t for t in toks if not re.search(r'[0-9]', t)))
    for n in (4, 3, 2):
        if len(toks) > n:
            _add(' '.join(toks[:n]))
    return cands


def _search_product_url(title):
    cands = _query_candidates_20270101(title)
    print('[yahoo-official] search candidates=%r' % (cands,), flush=True)
    for q in cands:
        url = _search_api(q)
        if url:
            print('[yahoo-official] search hit via api query=%r' % q, flush=True)
            return url
    if cands:
        url = _search_web(cands[-1]) or _search_playwright(cands[-1])
        if url:
            return url
    print('[yahoo-official] search: no product URL for any candidate', flush=True)
    return None

# Supersede the wrapper above: expand the HTML-derived pending
# queries (img alt / Amazon k= / quoted name) as well as the title,
# each with progressive shortening, API first.
def _search_product_url(title):
    bases = list(globals().get('_pending_queries') or []) + [title]
    cands = []
    for b in bases:
        for q in _query_candidates_20270101(b):
            if q not in cands:
                cands.append(q)
    print('[yahoo-official] search candidates=%r' % (cands,), flush=True)
    for q in cands:
        url = _search_api(q)
        if url:
            print('[yahoo-official] search hit via api query=%r' % q, flush=True)
            return url
    if cands:
        url = _search_web(cands[-1]) or _search_playwright(cands[-1])
        if url:
            return url
    print('[yahoo-official] search: no product URL for any candidate', flush=True)
    return None

# Helpers for the wrapper above (the original _search_product_url
# inlined the API call; there was no _search_api/_search_playwright).
def _search_api(q):
    try:
        from yahoo_api import YahooShoppingAPI
        items = YahooShoppingAPI().search_items(q, hits=5) or []
    except Exception as e:
        print('[yahoo-official] search api error query=%r: %s: %s' % (q, type(e).__name__, str(e)[:160]), flush=True)
        return None
    print('[yahoo-official] search api query=%r items=%d' % (q, len(items)), flush=True)
    for it in items:
        u = (it or {}).get('url') or ''
        if 'yahoo.co.jp' in u:
            return u
    return None


def _search_playwright(q):
    # _search_web already includes the Playwright fallback.
    return None
