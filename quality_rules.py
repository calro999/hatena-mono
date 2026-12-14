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
    "ブレスレット", "ピアス", "指輪", "キャラクター", "ぬいぐるみ",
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

def validate_quality(title, html, categories=None, existing_titles=None):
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
    if "PR" not in html[:600]:
        errors.append("PR表記が冒頭にない")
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


_orig_validate_quality = validate_quality
def validate_quality(*args, **kwargs):
    errs = list(_orig_validate_quality(*args, **kwargs) or [])
    html = args[1] if len(args) > 1 else kwargs.get("html", "")
    title = args[0] if args else kwargs.get("title", "")
    if __import__("re").search(r"「[^」]{16,}」", title or ""):
        errs = errs + ["タイトルに長い商品名の引用（テンプレ）"]
    if "['" in html or '["' in html:
        errs = errs + ["リスト表記が本文に混入"]
    return errs

_orig_validate=validate_quality
def validate_quality(title,html,categories=None,existing_titles=None):
    errs=list(_orig_validate(title,html,categories,existing_titles))
    for w in ["に変えた話","暮らしが変わった","使ってみた","買ってよかった","愛用しています"]:
        if w in title or w in html:
            errs.append("体験談っぽい表現: "+w)
    if len(title)>60:
        errs.append("タイトルが長すぎる")
    return errs
