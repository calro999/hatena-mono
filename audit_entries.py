import re
import urllib.request
import requests

def audit_hatena_today(date_path: str = "2026/12/14"):
    html = urllib.request.urlopen(f"https://mono-repo.hatenablog.jp/archive/{date_path}").read().decode("utf-8", errors="ignore")
    entries = re.findall(r'<a[^>]*class="entry-title-link"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, re.S)
    results = []
    for url, t in entries:
        page = requests.get(url, timeout=10).text
        body_m = re.search(r'<div class="entry-content[^"]*"[^>]*>(.*?)</div>\s*<footer', page, re.S)
        body = body_m.group(1) if body_m else page
        text = re.sub(r"<[^>]+>", " ", body)
        imgs = [i for i in re.findall(r'<img[^>]+src="([^"]+)"', body) if "b.hatena" not in i and "doubleclick" not in i]
        has_pr = ("PR" in text[:300] or "アフィリエイト" in text[:300] or "プロモーション" in text[:300])
        has_price = bool(re.search(r"\d{1,3}(?:,\d{3})+円", text))
        has_date = ("時点" in text or "2026" in text)
        has_merit = ("向く人" in text or "おすすめ" in text)
        has_demerit = ("デメリット" in text or "注意点" in text)
        has_faq = ("FAQ" in text or "よくある質問" in text or "Q." in text or "Q：" in text)
        ctas = len(re.findall(r'<a[^>]+href=["\']https?://[^"\']*(?:rakuten\.co\.jp|amazon\.co\.jp|yahoo\.co\.jp)[^"\']*["\'][^>]*>', body))
        results.append({
            "url": url, "imgs": len(imgs), "PR": has_pr, "Price": has_price,
            "Date": has_date, "Merit": has_merit, "Demerit": has_demerit,
            "FAQ": has_faq, "CTAs": ctas,
        })
    return results

if __name__ == "__main__":
    res = audit_hatena_today()
    for row in res:
        print(row)
