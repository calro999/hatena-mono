# Yahoo official short URL (yahoo.jp) issuer wiring 20261231
# Existing issuer: affiliate_browser.AffiliateBrowserExtractor
# (YAHOO_COOKIES_JSON login cookies -> share button -> copy -> clipboard).
# It was only called from emergency_20261215.py; main/category and draft
# flows used raw shopping.yahoo.co.jp URLs. This module wraps
# quality_gate apply/apply_item/check: replace raw Yahoo links with
# yahoo.jp, or search Yahoo Shopping API (YAHOO_CLIENT_ID) and insert CTA.
# If issuing fails, raw links are removed (official short URL only).
import os
import re
_OFFICIAL_RE = re.compile(r"https://yahoo\.jp/[^\"'\s<>]+")
_RAW_RE = re.compile(r"https://(?:shopping|store)\.yahoo\.co\.jp/[^\"'\s<>]+")
_cache = {}
def _issue(raw_url):
    if not raw_url:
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
            issued = AffiliateBrowserExtractor().get_yahoo_affiliate_url(raw_url)
            m = _OFFICIAL_RE.search(issued or "")
            result = m.group(0) if m else None
            if not result:
                print("[yahoo-official] failed to obtain yahoo.jp short URL")
        except Exception as e:
            print(f"[yahoo-official] issue error: {type(e).__name__}: {e}")
    _cache[raw_url] = result
    return result
def _search_product_url(title):
    q = re.sub(r"【[^】]*】|\[[^\]]*\]", " ", title or "")
    q = re.sub(r"(おすすめ|人気|ランキング|比較|レビュー|口コミ|徹底解説|選び方|最新|厳選)", " ", q)
    q = re.sub(r"\s+", " ", q).strip()[:80]
    if not q:
        return None
    if not os.getenv("YAHOO_CLIENT_ID"):
        print("[yahoo-official] YAHOO_CLIENT_ID not set; cannot search Yahoo")
        return None
    try:
        from yahoo_api import YahooShoppingAPI
        for item in YahooShoppingAPI().search_items(q, results=5) or []:
            url = item.get("url") or ""
            if _RAW_RE.match(url):
                return url
    except Exception as e:
        print(f"[yahoo-official] Yahoo search error: {type(e).__name__}: {e}")
    return None
def _cta(url):
    return ('<p class="yahoo-official-cta"><a href="' + url + '" target="_blank" rel="nofollow noopener sponsored">Yahoo!ショッピングで価格・在庫を確認する</a></p>')
def ensure_yahoo_official_link(title, html):
    if not html or not isinstance(html, str) or _OFFICIAL_RE.search(html):
        return html
    raw_urls = list(dict.fromkeys(_RAW_RE.findall(html)))
    for raw in raw_urls:
        issued = _issue(raw)
        if issued:
            html = html.replace(raw, issued)
    if _OFFICIAL_RE.search(html):
        return html
    issued = _issue(_search_product_url(title))
    if issued and raw_urls:
        for raw in raw_urls:
            html = html.replace(raw, issued)
        return html
    if raw_urls:
        print("[yahoo-official] removing raw Yahoo links (official URL only)")
        return re.sub(r'<a\b[^>]*href="https://(?:shopping|store)\.yahoo\.co\.jp/[^"]*"[^>]*>(.*?)</a>', r"\1", html, flags=re.S)
    if issued:
        cta = _cta(issued)
        html = html.replace("</p>", "</p>" + cta, 1) if "</p>" in html else cta + html
        html += cta
        print("[yahoo-official] inserted Yahoo official CTA")
    else:
        print("[yahoo-official] could not issue Yahoo official URL")
    return html
def install(gate):
    if getattr(gate, "_yahoo_official_installed", False):
        return gate
    orig_apply, orig_check = gate.apply, gate.check
    orig_apply_item = getattr(gate, "apply_item", None)
    def apply(title, html, *args, **kwargs):
        r = orig_apply(title, html, *args, **kwargs)
        if isinstance(r, tuple) and len(r) >= 2:
            return (r[0], ensure_yahoo_official_link(r[0], r[1])) + r[2:]
        if isinstance(r, str):
            return ensure_yahoo_official_link(title, r)
        return r
    def apply_item(*args, **kwargs):
        r = orig_apply_item(*args, **kwargs)
        if isinstance(r, dict) and r.get("html"):
            r["html"] = ensure_yahoo_official_link(r.get("title", ""), r["html"])
        elif isinstance(r, tuple) and len(r) >= 2 and isinstance(r[1], str):
            return (r[0], ensure_yahoo_official_link(r[0], r[1])) + r[2:]
        return r
    def check(title, html, *args, **kwargs):
        issues = list(orig_check(title, html, *args, **kwargs) or [])
        if _OFFICIAL_RE.search(html or ""):
            issues = [i for i in issues if "yahoo_link_missing" not in str(i)]
        elif not any("yahoo_link_missing" in str(i) for i in issues):
            issues.append("yahoo_link_missing_official_url_required")
        return issues
    gate.apply, gate.check = apply, check
    if orig_apply_item:
        gate.apply_item = apply_item
    gate._yahoo_official_installed = True
    return gate
