# -*- coding: utf-8 -*-
"""品質ゲート共通ルール（はてな）
- タイトル: 価格なし・独自キャッチコピー・文型重複禁止
- CTA: ラベルと遷移先ドメイン一致、最大3箇所
- カテゴリー: 既存カテゴリーのみ（ブランド名禁止）
- 構成: 前半に画像・価格・性能。型番/取得日は必須にしない
"""
import re

ALLOWED_CATEGORIES = [
    "生活家電", "キッチン用品", "収納・整理", "掃除・洗濯", "美容・健康",
    "ガジェット", "睡眠・寝具", "ペット用品", "旅行用品", "子育て用品", "暮らしの雑貨",
]

# 既存ジャンル内の検索キーワード -> カテゴリー
KEYWORD_CATEGORIES = {
    "電気毛布": "睡眠・寝具", "加湿器": "生活家電", "空気清浄機": "生活家電",
    "電気ケトル": "キッチン用品", "ホットプレート": "キッチン用品",
    "フライパン": "キッチン用品", "炊飯器": "キッチン用品", "電気圧力鍋": "キッチン用品",
    "収納ボックス": "収納・整理", "ハンガーラック": "収納・整理", "突っ張り棚": "収納・整理",
    "ロボット掃除機": "掃除・洗濯", "コードレス掃除機": "掃除・洗濯", "布団乾燥機": "掃除・洗濯",
    "ドライヤー": "美容・健康", "電動歯ブラシ": "美容・健康", "マッサージガン": "美容・健康",
    "ワイヤレスイヤホン": "ガジェット", "モバイルバッテリー": "ガジェット",
    "スマートウォッチ": "ガジェット", "LEDランタン": "暮らしの雑貨",
    "枕": "睡眠・寝具", "マットレス": "睡眠・寝具", "掛け布団": "睡眠・寝具",
    "猫トイレ": "ペット用品", "ペット用ベッド": "ペット用品", "ペット用給水器": "ペット用品",
    "スーツケース": "旅行用品", "トラベルポーチ": "旅行用品",
    "抱っこ紐": "子育て用品", "ベビーカー": "子育て用品",
    "防災グッズ": "暮らしの雑貨", "サーキュレーター": "生活家電",
    "除湿機": "生活家電", "電気ヒーター": "生活家電", "扇風機": "生活家電",
}

BANNED_ITEM_WORDS = [
    "牛革", "本革バッグ", "レザーバッグ", "財布", "アクセサリー", "ネックレス",
    "ブレスレット", "ピアス", "指輪", "キャラクター", "ぬいぐるみ", "ふるさと納税", "返礼品", "寄付金額",
]

BANNED_TITLE_PHRASES = [
    "購入前に知っておきたい実用アイテム", "スペック・デメリット・価格",
    "徹底レビュー", "完全ガイド", "おすすめランキング", "厳選アイテム",
    "の魅力と実力", "実用アイテム｜",
]

KNOWN_BRANDS = [
    "シャープ", "パナソニック", "日立", "東芝", "三菱", "ソニー", "ダイソン",
    "アイリスオーヤマ", "象印", "タイガー", "ニトリ", "無印良品", "山善",
    "ドウシシャ", "コイズミ", "テスコム", "バルミューダ", "デロンギ",
    "ティファール", "フィリップス", "ブラウン", "オムロン", "タニタ",
    "Anker", "anker", "ロジクール", "エレコム", "バッファロー", "Apple",
    "iPad", "iPhone", "ルンバ", "iRobot", "ダイキン", "コロナ", "トヨトミ",
    "サーモス", "象印マホービン", "ピーコック", "貝印", "京セラ", "和平フレイズ",
    "パール金属", "リッチェル", "アイリス", "天馬", "不動技研", "山崎実業",
    "tower", "Tower", "ジェルブレッド", "西川", "昭和西川", "フランスベッド",
    "サムソナイト", "プロテカ", "エース", "コンビ", "アップリカ", "ピジョン",
]

def category_for_keyword(keyword):
    if not keyword:
        return "暮らしの雑貨"
    for kw, cat in KEYWORD_CATEGORIES.items():
        if kw in keyword or keyword in kw:
            return cat
    return "暮らしの雑貨"

def category_for_title(title):
    t = title or ""
    for kw, cat in KEYWORD_CATEGORIES.items():
        if kw in t:
            return cat
    rules = [
        (("掃除機", "洗濯", "布団乾燥", "除湿"), "掃除・洗濯"),
        (("ドライヤー", "歯ブラシ", "美顔", "マッサージ"), "美容・健康"),
        (("イヤホン", "バッテリー", "スマートウォッチ", "充電"), "ガジェット"),
        (("枕", "マットレス", "布団", "電気毛布"), "睡眠・寝具"),
        (("猫", "犬", "ペット"), "ペット用品"),
        (("スーツケース", "旅行"), "旅行用品"),
        (("ベビー", "抱っこ"), "子育て用品"),
        (("収納", "ラック", "棚"), "収納・整理"),
        (("フライパン", "鍋", "ケトル", "炊飯", "キッチン"), "キッチン用品"),
        (("加湿器", "空気清浄", "ヒーター", "扇風機", "サーキュレーター"), "生活家電"),
    ]
    for words, cat in rules:
        if any(w in t for w in words):
            return cat
    return "暮らしの雑貨"

def extract_brand(title):
    for b in KNOWN_BRANDS:
        if b in (title or ""):
            return b
    return ""

def title_signature(title):
    t = title or ""
    t = re.sub(r"「[^」]+」", "「X」", t)
    t = re.sub(r"[0-9０-９,，]+", "#", t)
    t = re.sub(r"[A-Za-z][A-Za-z0-9\-]{2,}", "A", t)
    return t

def _strip_tags(html):
    return re.sub(r"<[^>]+>", " ", html or "")

def _validate_quality_legacy(title, html, categories=None, existing_titles=None):
    errors = []
    title = (title or "").strip()
    html = html or ""
    text = _strip_tags(html)
    if len(title) < 12:
        errors.append("タイトルが短すぎる")
    if re.search(r"[0-9０-９,，]+\s*円|[￥¥]\s*[0-9]", title):
        errors.append("タイトルに価格が含まれている")
    if re.search(r"20\d\d[-/年]", title):
        errors.append("タイトルに日付が含まれている")
    for p in BANNED_TITLE_PHRASES:
        if p in title:
            errors.append(f"テンプレタイトル文型: {p}")
    sig = title_signature(title)
    for other in (existing_titles or []):
        if not other or other == title:
            continue
        osig = title_signature(other)
        if sig == osig:
            errors.append("同日タイトル文型が重複")
            break
        if len(sig) > 16 and len(osig) > 16 and sig[:8] == osig[:8] and sig[-8:] == osig[-8:]:
            errors.append("同日タイトル文型が重複(冒頭/末尾)")
            break
    if "PR" not in html[:2500]:
        errors.append("PR表記が冒頭3行の直後にない")
    if re.search(r"(?<![0-9,])0\s*円", text):
        errors.append("価格0円が含まれている")
    prices = re.findall(r"([1-9][0-9,]{2,})\s*円", text)
    if not prices:
        errors.append("価格が本文にない")
    # 前半に画像・価格・性能
    half = html[:max(1, len(html) // 2)]
    half_text = _strip_tags(half)
    if "<img" not in half:
        errors.append("前半に商品画像がない")
    if not re.search(r"[1-9][0-9,]{2,}\s*円", half_text):
        errors.append("前半に価格がない")
    perf_words = ["性能", "使い勝手", "便利", "メリット", "できる", "機能", "快適", "時短", "手間"]
    if not any(w in half_text for w in perf_words):
        errors.append("前半に性能/使い勝手の説明がない")
    for need, label in [("向いている人", "向く人"), ("向いていない人", "向かない人"),
                        ("デメリット", "デメリット")]:
        if need not in text and label not in text:
            errors.append(f"{label}セクションがない")
    if "FAQ" not in text and "よくある質問" not in text:
        errors.append("FAQがない")
    else:
        q = len(re.findall(r"Q[0-9０-９]?[\.．:：]", text))
        a = len(re.findall(r"A[0-9０-９]?[\.．:：]", text))
        if q < 2 or a < 2:
            errors.append(f"FAQの質問/回答が不足 Q={q} A={a}")
    for bad in ["情報取得日", "取得日", "プレースホルダ", "{{TODO}}", "Lorem", "ここに", "○○", "△△"]:
        if bad in text:
            errors.append(f"不要/プレースホルダ表現: {bad}")
    if re.search(r"<li>\s*</li>", html):
        errors.append("空の箇条書きがある")
    # CTA検証
    anchors = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.S | re.I)
    ctas = []
    for href, inner in anchors:
        label = _strip_tags(inner).strip()
        if any(w in label for w in ["Amazon", "楽天", "Yahoo", "チェック", "見る", "購入"]):
            ctas.append((href, label))
    if len(ctas) > 3:
        errors.append(f"CTAが多すぎる: {len(ctas)}箇所")
    if not ctas:
        errors.append("CTAがない")
    for href, label in ctas:
        h = href.lower()
        if "Amazon" in label and "amazon.co.jp" not in h:
            errors.append(f"CTA不一致: Amazonラベル→{href[:60]}")
        if "楽天" in label and "rakuten.co.jp" not in h:
            errors.append(f"CTA不一致: 楽天ラベル→{href[:60]}")
        if "Yahoo" in label and "yahoo.co.jp" not in h:
            errors.append(f"CTA不一致: Yahooラベル→{href[:60]}")
    if categories is not None:
        for c in categories:
            if c not in ALLOWED_CATEGORIES:
                errors.append(f"許可外カテゴリー: {c}")
    return errors


_orig_validate_quality=_validate_quality_legacy
def _validate_quality_legacy(*args, **kwargs):
    errs = list(_orig_validate_quality(*args, **kwargs) or [])
    html = args[1] if len(args) > 1 else kwargs.get("html", "")
    title = args[0] if args else kwargs.get("title", "")
    if __import__("re").search(r"「[^」]{16,}」", title or ""):
        errs = errs + ["タイトルに長い商品名の引用（テンプレ）"]
    if "['" in html or '["' in html:
        errs = errs + ["リスト表記が本文に混入"]
    return errs

_orig_validate=_validate_quality_legacy
def _validate_quality_legacy(title,html,categories=None,existing_titles=None):
    errs=list(_orig_validate(title,html,categories,existing_titles))
    for w in ["の選び方","暮らしが整う","使ってみた","買ってよかった","愛用しています"]:
        if w in title or w in html:
            errs.append("体験談っぽい表現: "+w)
    if len(title)>60:
        errs.append("タイトルが長すぎる")
    return errs

# === dai確定ルール品質ゲート (2026-12-15) ===
import re as _re
_BANNED_TITLE=["私が","私の","私は","僕","変えてから","買ってから","使ってから","取り戻した","した話","劇的に","圧倒的","ガラリ","絶望","自由になった","殺されたくない","我が家","買ってよかった","使ってみた","使い心地","選び方","使ってみ","試してみ","実際に使","購入し","買ってみ","我が家","体験","レビュー","検証","チェックした","分かった","実感","おすすめ","徹底解説","完全ガイド","ランキング","スペック","叶える","使い勝手","解説","注意点","向く人","私の","掘り下げ","買いなのか","実力を確か","気になる","必見","人気アイテム","話題の","最新モデル","2026年","今年の","の魅力","まとめ"]
_GENERIC_FAQ=["購入前に確認すべき","配送や返品","公式ページでご確認","仕様や付属品は","在庫や価格は変動","一般的な注意点","販売ページでご確認","メーカー保証","返品・交換の条件","送料や配送"]
_PLACEHOLDER=["{{","}}","TODO","XXX","○○","□□","ここに","プレースホルダ","ダミー","example.com","価格未定","__YAHOO","__AFFILIATE","None円","nan円"]
_BRANDS=["sony","panasonic","sharp","toshiba","hitachi","mitsubishi","daikin","apple","samsung","dyson","irobot","shark","象印","タイガー","日立","東芝","シャープ","パナソニック","ソニー","三菱","ダイキン","ダイソン","アイリスオーヤマ","山善","ニトリ","無印良品","anker","logicool","ロジクール","バッファロー","エレコム"]
def _strip(h):
 return _re.sub(r"<[^>]+>"," ",h or "")
def validate_quality(title,html,categories=None,existing_titles=None,expected_price=None,expected_image=None,mode="public",**kw):
 errors=[]
 try: errors+=list(_validate_quality_legacy(title,html,categories,existing_titles) or [])
 except TypeError:
  try: errors+=list(_validate_quality_legacy(title,html) or [])
  except Exception: pass
 except Exception: pass
 t=(title or "").strip();h=html or "";text=_strip(h)
 if not t: errors.append("title empty")
 if _re.search(r"[0-9０-９][0-9０-９,，]*\s*円|[¥￥]\s*[0-9]",t): errors.append("title contains price")
 for w in _BANNED_TITLE:
  if w in t: errors.append("title banned/template/experience: "+w)
 if existing_titles and t in [str(x).strip() for x in existing_titles]: errors.append("title duplicate")
 for w in _PLACEHOLDER:
  if w in h and not (mode=="yahoo_draft" and w.startswith("__")): errors.append("placeholder: "+w)
 if _re.search(r"(?<![0-9,])0\s*円|[¥￥]\s*0(?![0-9])",text): errors.append("price zero")
 prices=[int(x.replace(",","")) for x in _re.findall(r"([0-9][0-9,]*)\s*円",text)]
 if not prices: errors.append("price missing in body")
 if expected_price:
  if int(expected_price) not in prices: errors.append("price mismatch vs Rakuten API")
  if any(p!=int(expected_price) for p in prices): errors.append("non-API price in body: "+str(prices))
 if prices and not _re.search(r"[0-9][0-9,]*\s*円",text[:1200]): errors.append("price not in opening")
 imgs=_re.findall(r'<img[^>]+src=["\']([^"\']*)',h,_re.I)
 if not imgs: errors.append("image missing")
 for src in imgs:
  if not src.startswith("http") or "placeholder" in src or "example" in src: errors.append("broken image: "+src[:80])
 if expected_image and expected_image not in h: errors.append("image mismatch vs Rakuten API")
 if imgs and h.find("<img")>len(h)//2: errors.append("image not in first half")
 faq_heads=len(_re.findall(r"よくある質問|FAQ",text))
 if faq_heads==0: errors.append("FAQ heading missing")
 if faq_heads>2: errors.append("FAQ duplicated")
 pairs=_re.findall(r"Q\s*[0-9０-９]+[.．:：]?\s*(.+?)\s*A\s*[0-9０-９]+[.．:：]?\s*(.+?)(?=Q\s*[0-9０-９]+[.．:：]|$)",text,_re.S)
 if len(pairs)<3: errors.append("FAQ pairs < 3: %d"%len(pairs))
 seen=set()
 for q,a in pairs:
  q=q.strip();a=a.strip()
  if len(q)<8: errors.append("FAQ question too short/empty")
  if len(a)<15: errors.append("FAQ answer too short/empty")
  if q in seen: errors.append("FAQ duplicate question")
  seen.add(q)
  for g in _GENERIC_FAQ:
   if g in q or g in a: errors.append("generic FAQ: "+g)
 links=_re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',h,_re.I|_re.S)
 amazon=[(u,_strip(l).strip()) for u,l in links if "amazon." in u]
 rakuten=[(u,_strip(l).strip()) for u,l in links if "rakuten." in u]
 yahoo=[(u,_strip(l).strip()) for u,l in links if "yahoo." in u or "valuecommerce" in u]
 if mode=="public":
  if len(amazon)!=1: errors.append("Amazon button must be exactly 1: %d"%len(amazon))
  elif amazon[0][1]!="Amazonでも同じ商品を探す": errors.append("Amazon label mismatch: "+amazon[0][1])
  if not rakuten: errors.append("Rakuten CTA missing")
  if yahoo: errors.append("Yahoo link in public article")
 for u,l in links:
  if "Amazon" in l and "amazon." not in u: errors.append("CTA label/domain mismatch Amazon: "+u[:60])
  if "楽天" in l and "rakuten." not in u: errors.append("CTA label/domain mismatch Rakuten: "+u[:60])
  if "Yahoo" in l and not ("yahoo." in u or "valuecommerce" in u or u.startswith("__")): errors.append("CTA label/domain mismatch Yahoo: "+u[:60])
 for c in (categories or []):
  cs=str(c).strip()
  if not cs: errors.append("category empty")
  if cs.lower() in _BRANDS: errors.append("brand in category: "+cs)
  if _re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 &._-]*",cs): errors.append("category not Japanese genre: "+cs)
 return sorted(set(errors))
# dai20261217: same gate for inspection; title catchcopy only, no mall/product/price
from quality_gate_20261217 import gate as _qg_gate
_qg_orig_validate=validate_quality
def validate_quality(title,html,categories=None,existing_titles=None,expected_price=None,expected_image=None,mode='public'):
    errors=list(_qg_orig_validate(title,html,categories,existing_titles,expected_price,expected_image,mode) or [])
    errors+=['quality_gate: '+r for r in _qg_gate(title,html,existing_titles)]
    return sorted(set(errors))
from quality_gate_20261217 import apply as _qg_apply
_qg_validate1=validate_quality
def validate_quality(title,html,categories=None,existing_titles=None,expected_price=None,expected_image=None,mode='public'):
    t,h,reasons=_qg_apply(title,html,existing_titles)
    errors=list(_qg_orig_validate(t,h,categories,existing_titles,expected_price,expected_image,mode) or [])
    errors+=['quality_gate: '+r for r in reasons]
    return sorted(set(errors))
