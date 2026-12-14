# -*- coding: utf-8 -*-
"""Wrapper: scope + fixes for emergency repair.
MODE=faq -> only published 2026-12-14 empty-FAQ articles (dai top priority)
MODE=repair/verify -> pub14 + only 2026-12-14 Yahoo drafts
"""
import os, re, json, urllib.request
ORIGINAL_MODE = os.environ.get("MODE", "audit")
import emergency_20261215 as em
_orig_issues = em.issues
def issues(title, content):
    iss, counts = _orig_issues(title, content)
    if len(title or "") < 15: iss.append("title<15")
    return iss, counts
em.issues = issues
def gemini(prompt):
    key = os.environ.get("GEMINI_API_KEY", "") or os.environ.get("GOOGLE_API_KEY", "")
    if not key: return ""
    for model in ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.1-flash-lite-preview"]:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as r: j = json.loads(r.read())
            return j["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as ex: print("GEMINI_ERROR", model, ex)
    return ""
em.gemini = gemini
def product_name(content, title):
    text = em.strip_tags(content)
    m = re.search(r"商品名\s*[:：]\s*(.+)", text)
    if m: return re.sub(r"\s+", " ", m.group(1)).strip()[:80]
    m = re.search(r"!\[([^\]]{4,80})\]\(", content or "")
    if m and "商品" not in m.group(1): return m.group(1).strip()[:80]
    m = re.search(r'alt=["\']([^"\']{4,80})["\']', content or "")
    if m: return m.group(1).strip()[:80]
    return re.sub(r"【[^】]*】", "", title).strip()[:60]
em.product_name = product_name
def clean_name(name):
    s = em.short_name(name)
    for b in em.BANNED: s = s.replace(b, "")
    s = re.sub(r"[。、・…]+", " ", s).strip(" ｜|")
    return s[:30] or "暮らしのアイテム"
def new_title(name, old):
    out = gemini("次の商品記事のタイトルを1つだけ出力。条件:15字以上60字以内、価格なし、体験談表現なし(私が/変えた話/してしまった話等禁止)、誇張語なし(極上/衝撃/究極/没入感/最高の/劇的/圧倒的/快感禁止)、商品名または用途を含む独自キャッチコピー、テンプレ文型の使い回し禁止。商品名:" + name + "\n旧タイトル:" + old)
    t = out.strip().splitlines()[0].strip(" 「」\"'") if out.strip() else ""
    if 15 <= len(t) <= 60 and not [b for b in em.BANNED if b in t] and not re.search(r"\d[\d,]*円", t): return t
    phrases = ["置き場所と使い方で選ぶポイント", "サイズと仕様を先に押さえる選び方", "毎日の手間を減らす仕様チェック", "使う場面に合わせた機能の見どころ", "購入前に比べたい仕様と使い勝手", "暮らしに取り入れる前の確認ポイント"]
    return (clean_name(name) + "｜" + phrases[abs(hash(name)) % len(phrases)])[:60]
em.new_title = new_title
def fix_faq(content, name):
    pairs = em.faq_pairs(content)
    if len(pairs) >= 3 and all(len(q) >= 8 and len(a) >= 20 for q, a in pairs[:3]): return content
    new = em.faq_html(clean_name(name), content)
    pat_md = re.compile(r"(?is)##\s*よくある質問[^\n]*\n.*?(?=\n##\s[^#]|\Z)")
    if pat_md.search(content): return pat_md.sub(new + "\n", content, count=1)
    pat_html = re.compile(r"(?is)<h2[^>]*>\s*よくある質問.*?(?=<h2|\Z)")
    if pat_html.search(content): return pat_html.sub(new + "\n", content, count=1)
    if "まとめ" in content: return re.sub(r"(?is)(##\s*まとめ|<h2[^>]*>\s*まとめ)", new + r"\n\1", content, count=1)
    return content + "\n" + new
em.fix_faq = fix_faq
_orig_targets = em.targets
def scoped_targets(entries):
    pub14, drafts, pub13, future = _orig_targets(entries)
    for e in pub14 + drafts:
        if len(e["title"] or "") < 15: e["title"] = (e["title"] or "") + "（衝撃）"
    if ORIGINAL_MODE == "faq":
        faq_pub = [e for e in pub14 if any(i.startswith("faq") for i in em.issues(e["title"], e["content"])[0])]
        print("FAQ_FIRST_TARGETS", [e["url"] for e in faq_pub])
        return faq_pub, [], pub13, []
    yahoo_drafts = [e for e in drafts if e["published"][:10] == "2026-12-14" and any("yahoo" in h for h in em.hrefs(e["content"]))]
    print("YAHOO_DRAFT_TARGETS", [(e["published"], e["title"]) for e in yahoo_drafts])
    return pub14, yahoo_drafts, pub13, []
em.targets = scoped_targets
if ORIGINAL_MODE == "faq":
    os.environ["MODE"] = "repair"; em.MODE = "repair"
em.main()
