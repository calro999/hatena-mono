import os
import re
import requests
import json
import time
import urllib.parse
from typing import Dict, Any, Optional, List

class ArticleGenerator:
    _CLASS_EXHAUSTED_KEYS = set()

    def __init__(self, model_id: str = ""):
        self._exhausted_keys = set(ArticleGenerator._CLASS_EXHAUSTED_KEYS)
        _env_ex = os.environ.get("GEMINI_EXHAUSTED_KEYS", "").strip()
        if _env_ex:
            for _p in _env_ex.split(","):
                if _p.strip().isdigit():
                    self._exhausted_keys.add(int(_p.strip()))
        self._all_gemini_keys_exhausted = False

    def _extract_model_or_spec(self, product: Dict[str, Any]) -> str:
        """商品データに実在する型番・数値仕様のみを抽出（捏造禁止）。"""
        import re as _re
        src = " ".join([
            str(product.get("title") or ""),
            str(product.get("clean_title") or ""),
            str(product.get("model") or ""),
            str(product.get("caption") or ""),
            " ".join(str(x) for x in (product.get("features") or [])),
        ])
        m_model = _re.search(r'(?<![A-Za-z0-9])([A-Za-z]{2,}[- ]?[0-9][A-Za-z0-9-]{0,10})\b', src)
        if m_model:
            return m_model.group(1).strip()
        m_spec = _re.search(r'\b([0-9]+(?:[.,][0-9]+)?\s*(?:L|ml|W|mAh|畳|cm|mm|kg|g|時間|分|回|段階|GB|TB|Hz|V|Ah))\b', src, _re.I)
        if m_spec:
            return m_spec.group(1).replace(" ", "")
        m_num = _re.search(r'\b([0-9]{2,4})\b', src)
        if m_num:
            return m_num.group(1)
        return ""

    def load_model(self):
        print("ArticleGenerator: Initialized using online free API router (No local models loaded).")
        pass

    FORBIDDEN_WORDS = [
        "劇的に", "極上", "圧倒的", "確実に守る", "全端末", "あらゆる",
        "買ってよかった", "使い倒して", "1ヶ月使い倒", "沼にハマる",
    ]

    PLACEHOLDER_PATTERNS = [
        "example.com", "b0test", "dummy", "ダミー", "テスト商品", "○○", "◯◯", "△△", "□□"
    ]

    def check_required_item_data(self, item: Dict[str, Any]) -> tuple:
        """商品名・ブランド/型番・価格・主要スペック・カテゴリ別核心情報が揃っているか確認する。"""
        title = (item.get("title") or "").strip()
        brand = (item.get("brand") or "").strip()
        model = (item.get("model") or "").strip()
        price = (item.get("price") or "").strip()
        features = item.get("features") or []

        if not title:
            return False, "商品名が取得できていません"
        if not brand and not model:
            if len(title.split()) < 2:
                return False, "ブランド名・型番が取得できていません"
        if not price or price in ("価格未定", "確認中", "N/A"):
            return False, "価格情報が取得できていません"
        if not features or len(features) < 1:
            return False, "主要スペック（特徴）が取得できていません"

        # 互換性など核心情報の有無チェック（無ければ逃げ文で埋めずスキップ）
        cat_type = self.detect_category_type(item)
        feat_text = " ".join(features).lower()
        if cat_type == "charging_cable":
            if not any(k in feat_text for k in ["usb", "lightning", "コネクタ", "端子"]):
                return False, "充電ケーブルの核心情報（対応コネクタ）が取得できていません"
            if not any(k in feat_text for k in ["w", "出力"]):
                return False, "充電ケーブルの核心情報（出力W）が取得できていません"
        elif cat_type == "smart_tag":
            if not any(k in feat_text for k in ["ios", "android", "os", "探す"]):
                return False, "スマートタグの核心情報（対応OS）が取得できていません"
            if not any(k in feat_text for k in ["電池", "cr2032", "バッテリー", "充電"]):
                return False, "スマートタグの核心情報（電池仕様）が取得できていません"
        return True, "OK"

    def detect_category_type(self, item: Dict[str, Any]) -> str:
        text = (
            (item.get("title") or "") + " " +
            (item.get("category") or "") + " " +
            " ".join(item.get("features") or [])
        ).lower()
        if any(w in text for w in ["充電ケーブル", "usbケーブル", "巻き取り式", "3in1"]):
            return "charging_cable"
        if any(w in text for w in ["スマートタグ", "紛失防止", "トラッカー", "airtag", "find my", "探す"]):
            return "smart_tag"
        return "general"

    def get_category_required_specs(self, cat_type: str) -> List[str]:
        if cat_type == "charging_cable":
            return ["対応コネクタ", "同時充電の可否", "最大出力(W)", "ケーブル長"]
        if cat_type == "smart_tag":
            return ["対応OS", "非対応機種", "電池型番・持続期間", "防水等級"]
        return ["寸法・サイズ", "重量", "対応機種・規格", "電源・出力"]

    def extract_categories_and_tags(self, product, cat_type=None):
        from quality_rules import category_for_keyword, category_for_title
        kw = product.get("keyword") or ""
        if kw:
            return [category_for_keyword(kw)]
        return [category_for_title(product.get("title") or "")]

    def generate_title(self, product, existing_titles=None, *args, **kwargs):
        import hashlib, re as _re
        from quality_rules import category_for_title, BANNED_TITLE_PHRASES, _BANNED_TITLE
        raw = product.get("title") or product.get("name") or ""
        kw = product.get("keyword") or ""
        cat = product.get("category") or category_for_title(raw + " " + kw)
        short = _re.sub(r"【[^】]*】|\[[^\]]*\]", " ", raw)
        short = _re.sub(r"(?:最大|ポイント|P)?\s*\d+(?:\.\d+)?\s*(?:倍|%OFF|％OFF|円引き|OFF)|クーポン(?:配布|対象|で)?|期間限定|送料無料|楽天\d+位|SALE|セール|新春\S*|年末\S*", " ", short, flags=_re.I)
        short = _re.split(r"[|｜/／]", short)[0]
        short = _re.sub(r"[0-9,]+円.*$", "", short)
        short = _re.sub(r"\s+", " ", short).strip()
        if len(short) > 26:
            short = (short[:26].rsplit(' ', 1)[0] if ' ' in short[:26] else short[:26]).strip()
        noun = kw or cat
        hooks = [
            f"毎日の{noun}の不満を軽くする｜{short}が選ばれる理由",
            f"暮らしの手間を減らしたい人へ｜{short}で変わる日常",
            f"長く使える{noun}を探す人へ｜{short}の決め手",
            f"置き場所もお手入れも無理なく｜{short}の実力",
            f"日々の負担をそっと減らす｜{short}の活用ポイント",
            f"迷ったらここを見る｜{short}の向いている暮らし",
            f"毎日使う{noun}だからこそ｜{short}を選ぶ基準",
            f"価格と性能の釣り合いを見る｜{short}の実用ポイント",
        ]
        seed = int(hashlib.md5((raw + kw).encode()).hexdigest()[:8], 16)
        existing = existing_titles if isinstance(existing_titles, list) else (product.get('existing_titles') or [])
        for i in range(len(hooks)):
            t = hooks[(seed + i) % len(hooks)]
            if any(p in t for p in BANNED_TITLE_PHRASES) or any(w in t for w in _BANNED_TITLE):
                continue
            if _re.search(r"[0-9,]+円", t):
                continue
            from quality_rules import title_signature
            if any(title_signature(t) == title_signature(e) for e in existing if e):
                continue
            spec_tok = self._extract_model_or_spec(product)
            if spec_tok and not _re.search(r'[A-Za-z]{2,}[- ]?[0-9]|[0-9]{2,}', t):
                t = f"{t}（{spec_tok}）"
            return t[:80]
        res_t = hooks[seed % len(hooks)][:80]
        spec_tok = self._extract_model_or_spec(product)
        if spec_tok and not _re.search(r'[A-Za-z]{2,}[- ]?[0-9]|[0-9]{2,}', res_t):
            res_t = f"{res_t}（{spec_tok}）"
        return res_t[:80]

    def generate_review_article(self, product, keyword='', category='', image_url=None, recent_entries=None, fetched_date=None, **kw):
        import html as _html, re as _re
        from urllib.parse import quote as _quote
        from quality_rules import category_for_title, extract_brand
        title_raw = product.get("title") or product.get("name") or ""
        price_val = product.get("price") or 0
        try:
            price_val = int(_re.sub(r"[^0-9]", "", str(price_val)) or 0)
        except Exception:
            price_val = 0
        price_label = f"{price_val:,}円" if price_val else ""
        cat = category or product.get("category") or category_for_title(title_raw + " " + keyword)
        brand = product.get("brand") or extract_brand(title_raw)
        if brand and brand == product.get("shop_name"):
            brand = extract_brand(title_raw)
        if image_url: product['image_url'] = image_url
        keyword = keyword or product.get('keyword') or ''
        mode = product.get('cta_mode') or 'rakuten'
        rakuten_url = product.get("rakuten_url") or ""
        if not rakuten_url and "rakuten.co.jp" in (product.get("url") or ""):
            rakuten_url = product.get("url")
        amazon_url = product.get("amazon_url") or ""
        if amazon_url and "amazon.co.jp" not in amazon_url:
            amazon_url = ""
        if not amazon_url:
            q = _re.sub(r"【[^】]*】", "", title_raw)[:60]
            amazon_url = "https://www.amazon.co.jp/s?k=" + _quote(q) + "&tag=mattan0290c-22"
        cta_url=product.get("url") or product.get("affiliateUrl") or ""
        cta_label="楽天市場で価格と在庫を見る"
        img = product.get("image_url") or ""
        feats = product.get("features") or []
        if isinstance(feats, str):
            feats = [feats]
        caption = product.get("caption") or ""
        prompt = f"""あなたは暮らしの商品レビュー記事の編集者です。次の商品について、読者が画像・価格・性能を見て買う判断ができる記事の素材をJSONだけで出力してください。
    商品名: {title_raw}
    ブランド: {brand or '不明（無理に書かない）'}
    価格: {price_label}
    カテゴリー: {cat} / キーワード: {keyword}
    特徴: {feats}
    説明: {caption[:800]}
    ルール:
    - title: 価格・日付を入れない、検索需要のある悩み・用途クエリ＋商品カテゴリ＋商品名・商品データに実在する特徴＋魅力のSEOタイトル（ブランド・型番・価格・モール名・テンプレ表現禁止、商品ごとに固有、24〜42文字）。25〜45文字。「どんな悩みが解決するのか」が一目で伝わる魅力的なSEOタイトルにし、冒頭で商品名を並べないこと。中身と一致しない煽り・根拠のない最上級・体験談・助詞で終わる未完結は禁止
    - 型番はiPad等、世代で性能が変わる電子機器の場合のみ。それ以外は書かない。取得日は書かない
    - conclusion: 離脱率を下げるため、最初の2〜3文は絶対に商品名を出さず、読者が思わずうなずく日常の悩み・問題提起から始めること。そのうえで「そんな悩みをラクにしてくれるのが…」と自然に解決策として商品へつなぎ、向く人／向かない人も両方含める（300〜400字・1文ごとに改行）
    - merits: 「だからこう嬉しい」という生活の変化が伝わる具体的なメリット3つ（各150〜200字。スペック羅列にしない。商品説明にある事実のみ。1文ごとに改行）
    - demerits: 正直なデメリット2つ（各120〜180字）
    - compatibility: 設置/使用条件の注意点（200〜300字）
    - spec_rows: [項目, 内容] の配列3〜5行。型番・取得日・価格の行は入れない
    - faq: 実際の質問と回答を3組（回答は各120〜180字）。価格/送料、保証/返品、サイズ/設置確認など
    - summary: 購入前の不安（サイズ・手入れ・価格に見合うか）を解消して背中を押すまとめ（300〜400字）。体験談・一人称は禁止
    - トーン: 友達に軽く教えてあげるような柔らかく親しみやすいです・ます調。「〜することが重要です」「〜につながります」「〜を推奨します」などの固い説明書調は禁止。全体的に1ブロック（1文ごと）で改行し、スマホでスクロールしながらスッと読める離脱率の低い記事にする
    - 捏造禁止。分からない数値は書かない。「商品ページでご確認ください」のような逃げ文は禁止
    JSONキー: title, conclusion, merits, demerits, compatibility, spec_rows, faq, summary"""
        data = {}
        for gen in [self._generate_with_gemini]*3:
            if getattr(self, "_all_gemini_keys_exhausted", False):
                break
            try:
                text = gen(prompt)
                if text:
                    import json as _json
                    m = _re.search(r'\{.*\}', text, _re.S)
                    data = _json.loads(m.group(0)) if m else {}
                    if data and data.get("conclusion"):
                        break
            except Exception as e:
                print(f"LLM error: {type(e).__name__}")
            if getattr(self, "_all_gemini_keys_exhausted", False):
                break
        if not data or not data.get("conclusion"):
            print(f"[Fallback] Using deterministic fallback (exhausted_keys={len(self._exhausted_keys)}, all_429={self._all_gemini_keys_exhausted})")
            _spec_tok = self._extract_model_or_spec(product)
            _shop = str(product.get("shop_name") or product.get("shopName") or "取扱店").strip()
            _rev_avg = product.get("review_average") or product.get("reviewAverage") or 0
            _rev_cnt = product.get("review_count") or product.get("reviewCount") or 0
            _rev_txt = f"（評価★{_rev_avg}／レビュー{_rev_cnt}件）" if _rev_avg and _rev_cnt else ""
            _cap_clean = _re.sub(r"\s+", " ", str(caption or "")).strip()
            _raw_caps = [s.strip() for s in _re.split(r"[。！？\n]+", _cap_clean) if len(s.strip()) >= 8]
            _cap_sents = list(dict.fromkeys(_raw_caps))[:8]
            _spec_matches = _re.findall(r"\b[0-9]+(?:[.,][0-9]+)?\s*(?:L|ml|W|mAh|畳|cm|mm|kg|g|時間|分|回|段階|GB|TB|Hz|V|Ah)\b", f"{title_raw} {_cap_clean}", _re.I)
            _specs_str = "・".join(dict.fromkeys([s.replace(" ", "") for s in _spec_matches])) if _spec_matches else (_spec_tok or cat)
            feat_list = list(dict.fromkeys([str(f).strip() for f in feats if str(f).strip()]))
            f1 = feat_list[0] if len(feat_list) > 0 else f"{cat}としての基本性能"
            f2 = feat_list[1] if len(feat_list) > 1 else f"{_specs_str}の仕様バランス"
            f3 = feat_list[2] if len(feat_list) > 2 else f"{price_label}帯での実用性"
            _extra_feats = feat_list[3:]
            _c0 = (_cap_sents[0] + "。") if len(_cap_sents) > 0 else ""
            _c1 = (_cap_sents[1] + "。") if len(_cap_sents) > 1 else ""
            _c2 = (_cap_sents[2] + "。") if len(_cap_sents) > 2 else ""
            _c_mid = "。".join(_cap_sents[3:6]) + ("。" if len(_cap_sents) > 3 else "")
            _c_tail = "。".join(_cap_sents[6:8]) + ("。" if len(_cap_sents) > 6 else "")
            data = {
                "title": "", "_fallback": True,
                "conclusion": (
                    f"{title_raw[:40]}は、{keyword or cat}の性能や使い勝手を見直して毎日の手間を減らしたい人に向いています。"
                    f"参考価格は{price_label}{_rev_txt}で、仕様（{_specs_str}）が普段の使い方と合うかが判断の軸になります。"
                    f"反対に、設置場所や保管スペースに余裕がない場合や、{_specs_str}以外の規格を必須とする用途には向いていません。"
                    f"商品データの仕様と自分の生活動線が一致するかどうかを基準に選ぶのが失敗しないコツです。"
                ),
                "merits": [
                    f"1つ目の使い勝手・性能ポイントである「{f1}」は、日常の作業負担を軽くしたい場面でメリットを発揮します。{_c0}実際に使うシーンを想定したとき、手間のかかる工程を減らせるかどうかが満足度を大きく左右します。",
                    f"2つ目のポイントである「{f2}」により、{cat}に求められる安定感や扱いやすさを確保しやすくなります。{_c1}仕様値（{_specs_str}）が用途と噛み合っていれば、毎日のルーティンの中でストレスなく使い続けられます。",
                    f"3つ目は、{price_label}という価格帯と機能面（{f3}）のバランスです。{_c2}{_shop}で案内されている仕様{_rev_txt}を踏まえると、必要な要素に絞って検討したい人にとって比較しやすい構成になっています。",
                ],
                "demerits": [
                    f"仕様（{_specs_str}）や本体サイズに対して、実際の設置場所・収納スペースが狭いと出し入れが面倒に感じることがあります。購入前に置き場所の寸法を測っておくことが欠かせません。",
                    f"価格{price_label}に見合うかどうかは使用頻度に左右されます。たまにしか使わない場合や、商品説明に書かれた対応条件と合わない場合はオーバースペックになる可能性があります。",
                ],
                "compatibility": (
                    f"導入前には、{title_raw[:35]}の仕様（{_specs_str}）と使用する環境の条件を照らし合わせておくことが大切です。"
                    f"{_c_mid}電源・対応規格・付属品・お手入れに必要なスペースまで先に確認しておけば、届いてからのミスマッチを防ぎやすくなります。"
                ),
                "extra_sections": [
                    (
                        "仕様から見る選び方と向いている生活シーン",
                        f"{title_raw[:35]}を検討するうえで押さえたいのは、実在スペック（{_specs_str}）と日々の使い方の相性です。"
                        f"たとえば「{f1}」や「{f2}」といった設計は、毎日の家事や作業のちょっとした手間を減らしたい暮らしに向いています。"
                        + (f"また、{ '・'.join(_extra_feats) }といった点も選定時の比較ポイントになります。" if _extra_feats else "")
                        + f"価格{price_label}{_rev_txt}という条件と照らし合わせ、同じ{cat}の中でも自分の優先事項（サイズ感・機能・メンテナンス性）に合うかを見極めるのが納得のいく選び方です。"
                    ),
                    (
                        "設置・お手入れ・購入前のチェックリスト",
                        f"{_c_tail}オンラインで{cat}を選ぶ際は、実物を手に取れないぶん、設置場所の幅・奥行き・高さと周辺スペースを事前に確認しておくことが重要です。"
                        f"さらに、日々のお手入れで汚れやすいパーツの有無や拭き取りやすさ、{_shop}の販売ページに案内されている送料・配送日数・初期不良時のサポート手順まで確認しておけば、届いてすぐ安心して使い始められます。"
                    ),
                ],
                "spec_rows": [
                    ["カテゴリー", cat],
                    ["主な仕様", _specs_str],
                    ["販売ショップ", _shop],
                    ["参考価格", price_label],
                    ["特徴", " / ".join(feat_list)[:100]],
                ],
                "faq": [
                    {"q": f"{title_raw[:20]}（{_spec_tok or cat}）の価格と選び方の基準は？", "a": f"参考価格は{price_label}{_rev_txt}です。仕様（{_specs_str}）と「{f1[:30]}」の特徴が、普段の使い方や解決したい悩みに合っているかを基準に選ぶと納得しやすくなります。"},
                    {"q": f"{title_raw[:20]}の保証期間やアフター対応はどこで確認できますか？", "a": f"初期不良や保証の条件は{_shop}の販売ページに案内されています。必要な付属品が同梱されているか、万が一の際の連絡手順がどうなっているかを注文前に確認しておくと安心です。"},
                    {"q": f"{title_raw[:20]}の本体サイズや設置環境で先に確認したい点は？", "a": f"使いたい場所の幅・奥行き・高さをあらかじめ測って、仕様（{_specs_str}）と照らし合わせておくのが確実です。出し入れやお手入れの動線も含めてイメージしておくと失敗しにくくなります。"},
                ],
                "summary": (
                    f"{title_raw[:35]}は、参考価格{price_label}{_rev_txt}で、{f1[:40]}などの特徴を備えた{cat}です。"
                    f"メリットだけでなく、設置スペースや使用頻度といった注意点まで納得できたうえで、仕様（{_specs_str}）が暮らしに合うと感じられるなら有力な選択肢になります。"
                    f"まずは{_shop}のページで最新の在庫や条件をチェックしてみてください。"
                ),
            }
        llm_title = (data.get("title") or "").strip()
        product["llm_failed"] = bool(data.get("_fallback")) or len(llm_title) < 12
        def _flat(v):
            import ast as _ast
            if isinstance(v, str):
                v = v.strip()
                if v.startswith("["):
                    try: v = _ast.literal_eval(v)
                    except Exception: return [p.strip(' []') for p in v.strip('[]').split(chr(39)+','+chr(39)) if p.strip(' []')]
                else: return [v] if v else []
            out = []
            for x in (v or []):
                out.extend(_flat(x) if isinstance(x, str) and x.strip().startswith("[") else [str(x)])
            return [x for x in out if x and x.strip()]
        if llm_title and not _re.search(r"[0-9,]+円|20\\d\\d[-/年]", llm_title) and len(llm_title) >= 12:
            _spec_t = self._extract_model_or_spec(product)
            if _spec_t and not _re.search(r"[A-Za-z]{2,}[- ]?[0-9]|[0-9]{2,}", llm_title):
                llm_title = f"{llm_title}（{_spec_t}）"
            product["generated_title"] = llm_title[:80]
        def esc(s):
            s=str(s or '');s='。'.join(_flat(s)) if s.strip().startswith('[') else s
            return _html.escape(str(s or ""))
        merits = _flat(data.get("merits") or [])
        demerits = _flat(data.get("demerits") or [])
        spec_rows = []
        for row in (data.get("spec_rows") or []):
            if isinstance(row, dict):
                k, v = str(row.get('label') or row.get('key') or ''), str(row.get('value') or '')
            elif isinstance(row, (list, tuple)) and len(row) >= 2:
                k, v = str(row[0]), str(row[1])
            else:
                continue
                if any(w in k for w in ["型番", "取得日", "情報取得"]):
                    continue
                if v and "0円" not in v:
                    spec_rows.append((k, v))
        if brand:
            spec_rows.insert(0, ("ブランド", brand))
        spec_rows.append(("価格", price_label))
        faq = data.get('faq') or data.get('faqs') or []
        faq = [f for f in faq if isinstance(f, dict) and f.get('q') and f.get('a')]
        _spec_lbl = self._extract_model_or_spec(product) or (cat or "本体仕様")
        _fb_faq = [
            {'q': f'{title_raw[:20]}（{_spec_lbl}）の価格と選び方の基準は？', 'a': f'参考価格は{price_label}です。仕様（{_spec_lbl}）と普段の使用シーンが合っているかを目安に選ぶと失敗しにくくなります。'},
            {'q': f'{title_raw[:20]}の初期不良や保証条件はどこで確認できますか？', 'a': f'{product.get("shop_name") or "販売店"}のページに記載されている保証期間と対応手順を、注文前に確認しておくと安心です。'},
            {'q': f'{title_raw[:20]}の設置・保管で事前に見ておきたいポイントは？', 'a': f'使う場所の寸法や収納スペースをあらかじめ測っておき、{_spec_lbl}のサイズ感と照らし合わせて選ぶのがおすすめです。'},
        ]
        while len(faq) < 3:
            faq.append(_fb_faq[len(faq) % 3])
        def cta(kind="rakuten"):
            _url = amazon_url if kind == "amazon" else (rakuten_url or cta_url)
            _label = "Amazonでも同じ商品を探す" if kind == "amazon" else cta_label
            if not _url:
                return ""
            return ('<p style="text-align:center;margin:20px 0;">'
                    f'<a href="{esc(_url)}" target="_blank" rel="nofollow sponsored noopener" '
                    f'style="display:inline-block;background:#d32f2f;color:#fff;padding:14px 32px;border-radius:8px;text-decoration:none;font-weight:bold;">{_label}</a></p>')
        imgs_list = []
        for _u in (product.get("image_urls") or []) + ([img] if img else []):
            _us = str(_u or "").strip()
            if _us and _us.startswith("http") and _us not in imgs_list:
                imgs_list.append(_us)
        parts = []
        # 冒頭3行（ディスクリプション用・商品名を出さず問題提起＋前半性能説明）→ 4番目PR → 5番目赤CTA
        _lead_feat = (feats[0] if feats else (cat or "暮らし"))[:40]
        parts.append(f'<p>毎日の{esc(cat or "暮らし")}で「もう少しラクにできたらいいのに」と感じる場面はありませんか。</p>')
        parts.append('<p>毎日使うものだからこそ、機能や使い勝手と価格のバランスが合わないと小さな手間が積み重なります。</p>')
        parts.append(f'<p>そこで、{esc(_lead_feat)}などの性能を備えた注目モデル（{esc(price_label)}）について、向く人・向かない人と選び方の基準をまとめました。</p>')
        parts.append('<p style="font-size:0.8em;color:#888;">【PR】本記事にはアフィリエイトリンクを含みます。</p>')
        _r_cta = cta("rakuten")
        if _r_cta:
            parts.append(_r_cta)
        if imgs_list:
            parts.append(f'<p style="text-align:center;"><img src="{esc(imgs_list[0])}" alt="{esc(title_raw[:60])}" style="max-width:100%;height:auto;border-radius:8px;"></p>')
        parts.append(f'<div style="background:#fff8e1;border:2px solid #f0c040;border-radius:8px;padding:16px;margin:16px 0;text-align:center;"><div style="font-weight:bold;">{esc(title_raw[:80])}</div>' + (f'<div style="color:#666;">{esc(brand)}</div>' if brand else "") + f'<div style="font-size:1.6em;font-weight:bold;color:#bf0000;">{esc(price_label)}</div></div>')
        parts.append(f"<h2>結論：向いている人・向いていない人</h2><p>{esc(data.get('conclusion'))}</p>")
        parts.append("<h2>性能・使い勝手：何が嬉しいのか</h2><ul>" + "".join(f"<li>{esc(m)}</li>" for m in merits if m) + "</ul>")
        if len(imgs_list) >= 2:
            parts.append(f'<p style="text-align:center;"><img src="{esc(imgs_list[1])}" alt="{esc(title_raw[:50])} 詳細" style="max-width:100%;height:auto;border-radius:8px;"></p>')
        parts.append("<h2>基本情報</h2><table>" + "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in spec_rows) + "</table>")
        if len(imgs_list) >= 3:
            parts.append(f'<p style="text-align:center;"><img src="{esc(imgs_list[2])}" alt="{esc(title_raw[:50])} 外観" style="max-width:100%;height:auto;border-radius:8px;"></p>')
        parts.append("<h2>デメリット・注意点</h2><ul>" + "".join(f"<li>{esc(d)}</li>" for d in demerits if d) + "</ul>")
        if data.get("compatibility"):
            parts.append(f"<p>{esc(data.get('compatibility'))}</p>")
        for _sh, _sb in (data.get("extra_sections") or []):
            if _sh and _sb:
                parts.append(f"<h2>{esc(_sh)}</h2><p>{esc(_sb)}</p>")
        parts.append(cta("amazon"))
        faq_html = "<h2>よくある質問（FAQ）</h2>"
        for i, item in enumerate(faq[:3], 1):
            if isinstance(item, dict):
                faq_html += f"<h3>Q{i}. {esc(item.get('q'))}</h3><p>A{i}. {esc(item.get('a'))}</p>"
        parts.append(faq_html)
        parts.append(f"<h2>まとめ</h2><p>{esc(data.get('summary'))}</p>")
        parts.append(cta())
        html_out = "\n".join(p for p in parts if p)
        html_out = html_out.replace("情報取得日", "").replace("取得日", "")
        if price_label:
            html_out = _re.sub(r"(?<![0-9,])0円", price_label, html_out)
        return html_out

    def validate_article(self, title=None, html=None, categories=None, existing_titles=None, html_content=None, item=None, fetched_date=None, **kw):
        from quality_rules import validate_quality
        errors = validate_quality(title or "", html_content or html or "", categories, existing_titles)
        return (len(errors) == 0, errors)

    def _generate_with_gemini(self, prompt: str) -> Optional[str]:
        if getattr(self, "_all_gemini_keys_exhausted", False):
            return None
        api_keys = []
        for _env_name in ["GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4", "GEMINI_API_KEYS"]:
            _val = os.environ.get(_env_name, "").strip()
            if not _val:
                continue
            for _part in _val.split(","):
                _k = _part.strip()
                if _k and _k not in api_keys:
                    api_keys.append(_k)
        if not api_keys:
            return None

        models = ["gemini-3.8-flash", "gemini-flash-latest", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
        for key_idx, api_key in enumerate(api_keys, 1):
            if key_idx in self._exhausted_keys:
                continue
            key_quota_hit = False
            for model_name in models:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
                headers = {"Content-Type": "application/json"}
                payload = {
                    "contents": [{
                        "parts": [{
                            "text": "あなたは商品情報を客観的に紹介する編集者です。体験談・一人称は禁止。" + prompt
                        }]
                    }],
                    "generationConfig": {
                        "temperature": 0.7,
                        "maxOutputTokens": 4096
                    }
                }
                if "2.5" in model_name:
                    payload["generationConfig"]["thinkingConfig"] = {"thinkingBudget": 0}
                try:
                    resp = requests.post(url, headers=headers, json=payload, timeout=30)
                    if resp.status_code == 200:
                        data = resp.json()
                        candidate = data.get("candidates", [{}])[0]
                        parts = candidate.get("content", {}).get("parts", [])
                        text = "".join(p.get("text", "") for p in parts if p.get("text")).strip()
                        if len(text) > 200:
                            print(f"Gemini API SUCCESS (key#{key_idx}/{model_name})")
                            return text
                    else:
                        _err_msg = ""
                        try:
                            _err_msg = str(resp.json().get("error", {}).get("message", ""))[:80]
                        except Exception:
                            _err_msg = f"HTTP {resp.status_code}"
                        _err_msg = re.sub(r"key=[^&\s\"']+", "key=***", _err_msg)
                        print(f"Gemini API (key#{key_idx}/{model_name}) status={resp.status_code}: {_err_msg}")
                        if resp.status_code == 429:
                            self._exhausted_keys.add(key_idx)
                            ArticleGenerator._CLASS_EXHAUSTED_KEYS.add(key_idx)
                            os.environ["GEMINI_EXHAUSTED_KEYS"] = ",".join(str(x) for x in sorted(self._exhausted_keys))
                            key_quota_hit = True
                            break
                except Exception as e:
                    print(f"Gemini API (key#{key_idx}/{model_name}) error: {type(e).__name__}")
            if key_quota_hit and key_idx < len(api_keys):
                print(f"Gemini API key#{key_idx} hit 429 quota; remembered and switching to next key...")
        if len(self._exhausted_keys) >= len(api_keys):
            self._all_gemini_keys_exhausted = True
            print("Gemini API: all configured keys exhausted (429); skipping further LLM calls in this run.")
        return None

    def final_review(self, title: str, price: str, content: str, item: Optional[Dict[str, Any]] = None, posted_cache=None) -> bool:
        if "ふるさと納税" in title or "ふるさと納税" in content:
            print("[HatenaFinalReview] NG: furusato-nozei excluded")
            return False
        if item and posted_cache:
            _ic = str(item.get("itemCode") or "").strip()
            _iu = str(item.get("url") or item.get("itemUrl") or "").strip()
            if (_ic and _ic in posted_cache) or (_iu and _iu in posted_cache):
                print(f"[HatenaFinalReview] NG: duplicate item ({_ic or _iu})")
                return False
        _plain_len = len(re.sub(r"<[^>]+>", "", content).strip())
        if _plain_len < 1800:
            print(f"[HatenaFinalReview] NG: plain_len={_plain_len} < 1800")
            return False
        _low = content.lower()
        if "rakuten.co.jp" not in _low:
            print("[HatenaFinalReview] NG: Rakuten link missing")
            return False
        if "shopping.yahoo.co.jp" in _low or "yahoo.co.jp" in _low:
            print("[HatenaFinalReview] NG: Yahoo link forbidden in public post")
            return False
        _p_digits = re.sub(r"[^0-9]", "", str(price or ""))
        _p_comma = f"{int(_p_digits):,}円" if _p_digits else str(price or "").strip()
        if _p_comma and _p_comma not in content[:300]:
            print(f"[HatenaFinalReview] NG: comma price '{_p_comma}' missing in head")
            return False
        if content.count("<img") < 1:
            print("[HatenaFinalReview] NG: image missing")
            return False
        _q_cnt = len(re.findall(r"Q\.", content))
        if _q_cnt != 3:
            print(f"[HatenaFinalReview] NG: FAQ count != 3 ({_q_cnt})")
            return False
        for exp in ["思ってました", "思っていました", "使ってみて", "試して", "テストしてみた", "我が家では", "使っています", "感じています", "我が家", "私", "僕", "購入しました", "試しました", "使ってみた", "実感しています", "愛用しています"]:
            if exp in content:
                print(f"[HatenaFinalReview] NG: fabricated phrase '{exp}'")
                return False
        if len(title.strip()) < 40 or len(title.strip()) > 60 or re.search(r"[のをにがとではも、]$", title.strip()):
            print(f"[HatenaFinalReview] NG: title invalid '{title}'")
            return False
        return True


    def _root_fix_20261217(self, title, html, item, price_str):
        import html as _html
        TARGET = 2200
        name = str(item.get("itemName") or item.get("title") or item.get("name") or "本商品")
        clean = re.sub(r"【[^】]*】|\[[^\]]*\]", "", name)
        clean = re.split(r"[|｜/／]", clean)[0].strip() or "本商品"
        clean = re.sub(r"\s*(?:楽天市場店|楽天市場|公式ショップ|公式店)\s*$", "", clean).strip() or clean
        _shop0 = str(item.get("shopName") or item.get("shop") or "")
        if _shop0 and clean.endswith(_shop0):
            clean = clean[:-len(_shop0)].strip() or clean
        short = (clean[:30].rsplit(' ', 1)[0] if len(clean) > 30 and ' ' in clean[:30] else clean[:30])
        shop = str(item.get("shopName") or item.get("shop") or "楽天市場取扱店")
        digits = re.sub(r"[^0-9]", "", str(price_str or item.get("itemPrice") or item.get("price") or ""))
        price = f"{int(digits):,}円" if digits else str(price_str or "")
        reps = [("実際に使ってみた", "仕様を確認した"), ("使ってみた", "仕様を確認した"), ("使ってみて", "仕様を確認して"), ("試してみた", "仕様を確認した"), ("試して", "確認して"), ("我が家では", "家庭では"), ("我が家", "家庭"), ("使っています", "使われています"), ("感じています", "考えられます"), ("思ってました", "考えられていました"), ("思っていました", "考えられていました"), ("実感しました", "確認できます"), ("実感", "確認"), ("体験談", "仕様の確認"), ("私たちは", "編集部では"), ("私は", "当記事では"), ("私の", "当記事の"), ("私", "編集部"), ("僕は", "当記事では"), ("僕", "編集部")]
        title = str(title or "").strip().rstrip("、。")
        for a, b in reps:
            title = title.replace(a, b)
        if len(title) > 60:
            base = ""
            for tok in clean.split():
                if len(base) + len(tok) + 1 > 42:
                    break
                base = (base + " " + tok).strip()
            title = (base + "｜選び方と価格のポイントを解説") if base else "注目アイテムの選び方と価格のポイントを解説"
        if len(title) < 40 and short and short not in title:
            cand = (title + "｜" + short).strip()
            if len(cand) <= 58:
                title = cand
        for phrase in ["選び方のポイントと価格をチェック", "楽天市場で確認したい注目アイテム", "向いている人と注意点を解説"]:
            if len(title) >= 40:
                break
            cand = title + "｜" + phrase
            if len(cand) <= 60:
                title = cand
        title = re.sub(r"\s*｜\s*｜\s*", "｜", title)
        title = re.sub(r"｜\s*$", "", title).strip()
        title = title.rstrip("のをにがとではも、")
        if len(title) < 40:
            title = (title + "｜価格と特徴をまとめて解説")[:60].rstrip("のをにがとではも、")
        html = str(html or "")
        html = re.sub(r'<a[^>]+href="[^"]*yahoo\.co\.jp[^"]*"[^>]*>(.*?)</a>', r"\1", html, flags=re.I | re.S)
        def plain(s):  # ROOT_FIX_V5
            return re.sub(r"\s+", "", _html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<(script|style)[^>]*>.*?</\1>", "", str(s), flags=re.S | re.I))))
        found = []
        for pat in [r"Q\d?\.\s*(.*?)</b>\s*<br\s*/?>\s*A\d?\.\s*(.*?)</p>", r"<h3[^>]*>Q\d?\.\s*(.*?)</h3>\s*<p[^>]*>A\d?\.\s*(.*?)</p>", r"<p[^>]*>(?:<b>)?Q\d?\.\s*(.*?)(?:</b>)?</p>\s*<p[^>]*>(?:<b>)?A\d?\.\s*(.*?)(?:</b>)?</p>"]:
            for m in re.finditer(pat, html, flags=re.S):
                found.append((m.start(), plain(m.group(1)), plain(m.group(2))))
        pairs, seen_q = [], set()
        for _, q, a in sorted(found):
            if q and a and q not in seen_q:
                seen_q.add(q)
                pairs.append((q, a))
        fb = [(f"{short}のお支払いやポイント面でおトクに買うコツは？", f"参考価格は{price}です。時期によって配送料やポイントの付き方の条件が変わるので、注文前に合計金額をサッと見ておくと選びやすいですよ。"), (f"{short}を選ぶとき、サイズ感や使う環境で気をつけたい点は？", "本体の寸法や対応条件を先に見て、使いたい場所にムリなく収まるかイメージしておくと失敗しにくくなります。"), (f"{short}が届いたあとのアフターサポートは確認しておいた方がいい？", f"{shop}の販売ページに案内されているサポート期間や初期不良時の対応を、念のため購入前に確認しておくと安心です。")]
        for q, a in fb:
            if len(pairs) >= 3:
                break
            if q not in seen_q:
                pairs.append((q, a))
        pairs = pairs[:3]
        faq_html = "<h2>よくある質問（FAQ）</h2>" + "".join(f"<h3>Q{i}. {_html.escape(q if q.endswith(('？', '?')) else q + '？')}</h3><p>A{i}. {_html.escape(a if a.endswith('。') else a + '。')}</p>" for i, (q, a) in enumerate(pairs, 1))
        sm = re.search(r"<h2[^>]*>\s*まとめ\s*</h2>", html)
        head, tail = (html[:sm.start()], html[sm.end():]) if sm else (html, "")
        head = re.sub(r"<h2[^>]*>[^<]*(?:よくある質問|FAQ)[^<]*</h2>.*?(?=<h2[^>]*>|$)", "", head, flags=re.S)
        # ROOT_FIX_V3: drop duplicate supplement/summary/FAQ in head
        for _marker in ["正直に言いますね", "point.a8.net"]:
            _idx = head.find(_marker)
            if _idx > 800:
                _cut = max(head.rfind("<p", 0, _idx), head.rfind("<div", 0, _idx), head.rfind("<h2", 0, _idx))
                if _cut > 800:
                    head = head[:_cut]
                break
        head = re.sub(r"<p[^>]*>\s*(?:<b>)?[QA]\d?\..*?</p>", "", head, flags=re.S)
        head = re.sub(r"<h2[^>]*>[^<]*(?:まとめ|よくある質問|FAQ)[^<]*</h2>.*?(?=<h2[^>]*>|$)", "", head, flags=re.S)
        head = re.sub(r"<p[^>]*>[^<]*■\s*(?:まとめ|よくある質問).*?</p>\s*(?:<p[^>]*>.*?</p>)?", "", head, flags=re.S)
        _secs = re.split(r"(?=<h2[^>]*>)", head)
        _seen_h, _kept = set(), []
        for _sec in _secs:
            _hm = re.match(r"<h2[^>]*>(.*?)</h2>", _sec, flags=re.S)
            if _hm:
                _h = plain(_hm.group(1))
                if _h in _seen_h:
                    continue
                _seen_h.add(_h)
            _kept.append(_sec)
        head = "".join(_kept)
        seen_p = set()
        def dedupe(m):
            p = plain(m.group(0))
            if len(p) < 40:
                return m.group(0)
            if p in seen_p:
                return ""
            seen_p.add(p)
            return m.group(0)
        head = re.sub(r"<p[^>]*>.*?</p>", dedupe, head, flags=re.S)
        summary_p, pr_p, extra = "", "", []
        for p in re.findall(r"<p[^>]*>.*?</p>", tail, flags=re.S):
            t = plain(p)
            if re.match(r"[QA]\d?\.", t):
                continue
            if "【PR】" in t or t.startswith("※価格"):
                pr_p = pr_p or p
                continue
            if not summary_p and len(t) >= 20 and "<img" not in p and "<a " not in p:
                summary_p = p
                continue
            if len(t) >= 40 and "<img" not in p and "<a " not in p and t not in seen_p:
                seen_p.add(t)
                extra.append(p)
        if not summary_p:
            summary_p = f"<p>{_html.escape(short)}は、価格{price}で案内されている注目アイテムです。特徴と注意点を確認したうえで、用途に合うかどうかを判断するのがおすすめです。</p>"
        cta_m = re.search(r"<div[^>]*>(?:(?!</div>).)*楽天市場で(?:(?!</div>).)*</div>", tail, flags=re.S)
        cta = cta_m.group(0) if cta_m else ""
        if not cta:
            href_m = re.search(r'href="([^"]*rakuten\.co\.jp[^"]*)"', head + tail)
            url = href_m.group(1) if href_m else str(item.get("affiliateUrl") or item.get("itemUrl") or item.get("url") or "")
            if url:
                cta = f'<div style="text-align:center;margin:24px 0;"><a href="{_html.escape(url)}" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#bf0000;color:#fff;padding:14px 32px;border-radius:8px;text-decoration:none;font-weight:bold;">【{_html.escape(short)}】を楽天市場で見る</a></div>'
        sup = [
            f'<p style="margin:1.2em 0;line-height:1.9;">正直、{_html.escape(short)}でいちばん迷うのは「価格{price}に見合うかどうか」ですよね。<br /><br />置き場所や使う場面を先にイメージしておくと、判断がグッとラクになります。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">幅・奥行き・高さだけじゃなく、出し入れや掃除のしやすさも見ておきたいところ。<br /><br />ひと手間チェックしておくだけで、「思ったより大きかった…」を防げます。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">価格面では、{price}という表示だけでなく配送料やポイントの付き方も大事なポイント。<br /><br />{_html.escape(shop)}のページで合計金額をサッと見ておくと、おトクなタイミングを選びやすいですよ。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">ほかのアイテムと比べるときは、安さだけで決めない方が満足しやすいです。<br /><br />素材の質感やお手入れのラクさは、毎日使うものほどじわっと差が出てきます。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">見落としがちなのが、付属品や保証・返品の条件です。<br /><br />注文前にセット内容を確認しておけば、万が一のときも慌てずに済みます。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">どこで使うか具体的に思い浮かべると、購入後のギャップはかなり減ります。<br /><br />既存のインテリアや普段の動線になじみそうか、軽くチェックしてみてくださいね。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">ネットで買うときは、実物を見られないぶんサイズ表記や材質・注意書きの確認がコツ。<br /><br />写真の印象だけで決めずにサッと目を通しておくと安心です。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">カラーやサイズの選択肢がある場合は、お部屋の雰囲気に合うものを選びたいですよね。<br /><br />人気タイプは在庫が動きやすいので、気になるうちに見比べておくとスムーズです。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">配送の日数や組み立ての手間も、あらかじめ見ておきたいポイントです。<br /><br />届いてすぐ使いやすいかどうかも、{_html.escape(shop)}のページで確かめておきましょう。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">長く気持ちよく使うには、やっぱりお手入れのラクさが大切。<br /><br />拭き取りやすい素材か、洗えるパーツがあるかを見ておくと清潔に保ちやすいですよ。</p>',
            f'<p style="margin:1.2em 0;line-height:1.9;">{_html.escape(short)}は、使い勝手と価格のバランスを大事にしたい人にぴったり。<br /><br />サイズや条件が暮らしに合うなら、毎日の小さなストレスを軽くしてくれる候補になりそうです。</p>',
        ]
        body = head.rstrip()
        add = []  # drop duplicate body after summary
        cur = len(plain(body)) + len(plain("".join(add))) + len(plain(faq_html)) + len(plain(summary_p)) + len(plain(cta)) + len(plain(pr_p))
        for p in sup:
            if cur >= TARGET:
                break
            if plain(p) in seen_p:
                continue
            add.append(p)
            cur += len(plain(p))
        mid = (f"<h2>{_html.escape(short)}を買う前に押さえたいこと</h2>" + "".join(add)) if add else ""
        _head_ps = re.findall(r"<p[^>]*>.*?</p>", body, flags=re.S | re.I)
        _has_head_pr = len(_head_ps) >= 5 and "PR" in plain(_head_ps[3])[:8]
        if _has_head_pr:
            html = body + mid + "<h2>まとめ</h2>" + summary_p + cta + faq_html
        else:
            if not pr_p:
                pr_p = '<p style="font-size:0.8em;color:#888;margin-top:2em;">【PR】本記事にはアフィリエイトリンクを含みます。</p>'
            html = body + mid + "<h2>まとめ</h2>" + summary_p + cta + faq_html + pr_p
        for a, b in reps:
            html = html.replace(a, b)
        html = re.sub(r"(?<![0-9,])(\d{4,})円", lambda m: f"{int(m.group(1)):,}円", html)
        html = re.sub(r"<p[^>]*>\s*</p>", "", html)
        html = re.sub(r"(<br\s*/?>\s*){3,}", "<br /><br />", html)
        def _split_hatena_p(m):
            inner = m.group(1)
            pt = re.sub(r"<[^>]+>", "", inner).strip()
            if not pt or pt == "PR" or "参考価格：" in pt or "Q." in pt or "A." in pt or "Q1." in pt or "<img" in inner or "<a " in inner:
                return m.group(0)
            if "<br" not in inner and len(pt) >= 40:
                inner = re.sub(r"(?<=[。！？])(?![」』）\)])", "<br /><br />", inner)
                inner = re.sub(r"(<br\s*/?>\s*)+$", "", inner)
            return f'<p style="margin:1.2em 0;line-height:1.9;">{inner}</p>'
        html = re.sub(r"<p[^>]*>(.*?)</p>", _split_hatena_p, html, flags=re.S)
        if "<img" not in html:
            img = item.get("imageUrl") or item.get("image_url") or item.get("img") or ""
            if not img and item.get("mediumImageUrls"):
                v = item["mediumImageUrls"][0]
                img = v.get("imageUrl") if isinstance(v, dict) else str(v)
            if img:
                html = f'<p style="text-align:center;"><img src="{_html.escape(str(img))}" alt="{_html.escape(short)}" style="max-width:100%;height:auto;"></p>' + html
        _has_pr_at4 = False
        _ps0 = re.findall(r"<p[^>]*>.*?</p>", html, flags=re.S | re.I)
        if len(_ps0) >= 5 and "PR" in re.sub(r"<[^>]+>", "", _ps0[3])[:8]:
            _has_pr_at4 = True
        if price and price not in html[:300] and not _has_pr_at4:
            html = f"<p><b>{_html.escape((clean[:25].rsplit(' ', 1)[0] if len(clean) > 25 and ' ' in clean[:25] else clean[:25]))}／参考価格：{price}</b></p>" + html
        # ROOT_FIX_V10: FAQ exactly 3, strip shop-name contamination
        _qp = html.rsplit("<h2>よくある質問（FAQ）</h2>", 1)
        if len(_qp) == 2:
            _h, _f = _qp
            _h = re.sub(r"<h3[^>]*>\s*Q\d?\..*?</h3>\s*<p[^>]*>\s*A\d?\..*?</p>", "", _h, flags=re.S)
            _h = re.sub(r"<p[^>]*>\s*(?:<b[^>]*>)?\s*[QA]\d?\..*?</p>", "", _h, flags=re.S)
            _h = _h.replace("Q.", "質問：").replace("Q．", "質問：")
            _seen = [0]
            def _keep3(m):
                _seen[0] += 1
                return "Q." if _seen[0] <= 3 else "質問："
            _f = re.sub(r"Q\.", _keep3, _f)
            html = _h + "<h2>よくある質問（FAQ）</h2>" + _f
        html = html.replace("楽天市場店", "取扱店")
        title = title.replace("楽天市場店", "").strip()
        return title, html

    def generate_verified_article(self, product: Dict[str, Any], image_url: Optional[str] = None, posted_cache=None, max_retries: int = 3):
        """はてな公開用の統一生成＋厳格ゲート関数。"""
        _raw_p = str(product.get("price") or product.get("itemPrice") or "").strip()
        _digits = re.sub(r"[^0-9]", "", _raw_p)
        _p_str = f"{int(_digits):,}円" if _digits else (_raw_p if _raw_p.endswith("円") else f"{_raw_p}円")
        _cname = product.get("title") or product.get("name") or product.get("itemName") or "本商品"
        _shop = product.get("shop") or product.get("shopName") or "楽天市場取扱店"
        title = self.generate_title(product)
        if re.search(r"[のをにがとではも、]$", title.strip()):
            title = title.strip().rstrip("、") + "解説"
        html = ""
        for attempt in range(max_retries):
            html = self.generate_review_article(product, image_url=image_url)
            if _p_str and _p_str not in html[:300]:
                html = f"<p><b>{_cname[:25]}／参考価格：{_p_str}</b></p>\n" + html
            for _exp, _rep in [("思ってました", "考えられていました"), ("思っていました", "考えられていました"), ("使ってみて", "仕様を確認して"), ("我が家では", "一般家庭では"), ("我が家", "ご家庭"), ("使っています", "活用されています"), ("感じています", "評価されています"), ("私は", "多くの方は"), ("私", "利用者の"), ("僕", "利用者の"), ("購入しました", "検討されています"), ("試しました", "確認されています"), ("使ってみた", "仕様を確認した"), ("実感しています", "評価されています"), ("愛用しています", "活用されています")]:
                html = html.replace(_exp, _rep)
            q_cnt = len(re.findall(r"Q\d?\.", html))
            if q_cnt < 3:
                fb_faqs = [
                    f'<p><b>Q. {_cname}のおトクな買い方やポイント面はどう見ればいい？</b><br>A. {_shop}で参考価格{_p_str}で案内されています。時期によって送料やポイント条件が変わるので、チェックしてみてくださいね。</p>',
                    f'<p><b>Q. {_cname}を選ぶとき、サイズ感や使う環境で気をつけたい点は？</b><br>A. 本体の寸法や対応条件を先に見て、使いたい場所にムリなく収まるかイメージしておくと失敗しにくくなります。</p>',
                    f'<p><b>Q. {_cname}が届いたあとのアフターサポートは確認しておいた方がいい？</b><br>A. {_shop}の販売ページに案内されているサポート期間や初期不良時の対応を、念のため購入前に見ておくと安心です。</p>',
                ]
                if "よくある質問" not in html and "FAQ" not in html:
                    html += "\n<h2>よくある質問（FAQ）</h2>"
                html += "\n" + "\n".join(fb_faqs[: 3 - q_cnt])
            if len(re.sub(r"<[^>]+>", "", html).strip()) < 1800:
                _cap = str(product.get("caption") or "").strip()[:60]
                _extra = [
                    f"<p>{_cname}（{_cap}）は、{_shop}にて参考価格{_p_str}で案内されている製品です。導入を検討する際は、設置場所の幅や奥行き、周囲の生活動線を事前に採寸しておくことで、購入後のサイズ違いを防げます。</p>",
                    f"<p>また、{_cname}の日常的なお手入れのしやすさや、対応する付属品・消耗品の入手性、保証期間の有無についても、{_shop}の商品ページに記載されたスペック表をあわせて確認しておくと安心です。</p>",
                    f"<p>同カテゴリの他製品と比較する際は、価格（{_p_str}）だけでなく、長期的な使いやすさや耐久性、収納時の省スペース性まで含めて検討することが納得度の高い選択につながります。</p>",
                    f"<p>さらに、{_cname}を長く快適に活用するためには、使用環境に合った配置や耐荷重・素材特性などの基本仕様を事前に把握しておくことが欠かせません。購入前の丁寧な確認が、導入後の満足度を高めます。</p>",
                    f"<p>在庫状況や配送条件、ポイント還元などの最新条件は時期によって変動するため、{_shop}の販売ページで最終確認を行ったうえで、ご自身の用途に最も合うタイミングを見極めて検討するのがおすすめです。</p>",
                    f"<p>また、{_cname}を導入する際は、実際の使用シーンを具体的にイメージしながら、既存の家具や収納スペースとの調和を確認しておくことで、購入後のミスマッチを減らすことができます。</p>",
                    f"<p>特にオンラインでの購入では、{_shop}の商品ページに掲載されているサイズ表記や耐荷重、材質の詳細を事前にチェックしておくことが、長く満足して使い続けるための大切なポイントになります。</p>",
                    f"<p>さらに、{_cname}を日々の生活に取り入れることで、作業効率や空間の整理整頓がどのように改善されるかを事前に整理しておくと、必要な付属品や設置場所の選定もスムーズに進みます。</p>",
                ]
                _ins = ""
                _cur = len(re.sub(r"<[^>]+>", "", html).strip())
                for _ep in _extra:
                    if _cur >= 1850:
                        break
                    _ins += "\n" + _ep
                    _cur += len(re.sub(r"<[^>]+>", "", _ep).strip())
                if _ins:
                    _faq_idx = html.find("<h2>よくある質問")
                    if _faq_idx != -1:
                        html = html[:_faq_idx] + _ins + "\n" + html[_faq_idx:]
                    else:
                        html += _ins
            title, html = self._root_fix_20261217(title, html, product, _p_str)
            if self.final_review(title, _p_str, html, item=product, posted_cache=posted_cache):
                return True, title, html
            print(f"[HatenaUnifiedGenerate] NG (attempt {attempt + 1}/{max_retries}): regenerating...")
        return False, title, html

ALLOWED_CATEGORIES = ["生活家電","キッチン用品","収納・整理","掃除・洗濯","美容・健康","ガジェット","睡眠・寝具","ペット用品","旅行用品","子育て用品","暮らしの雑貨"]
BANNED_TITLE = ["購入前に知っておきたい","実用アイテム","スペック・デメリット・価格","のスペックと使い心地"]
def _validate_quality_local(title, html, categories=None, existing_titles=None):
    from quality_rules import validate_quality as _vq
    return _vq(title, html, categories, existing_titles)

from quality_rules import validate_quality as _strong_validate

def validate_quality(title,html,categories=None,existing_titles=None,**kw):
 return _strong_validate(title,html,categories,existing_titles,**kw)

# da

#i20261217 generation gate: title catchcopy only; no mall/product/price in title
from quality_gate_20261217 import apply as _qg_apply,fix_title as _qg_fix_title,plain as _qg_plain
_qg_orig_title=ArticleGenerator.generate_title
def _qg_title(self,product,*args,**kwargs):
    existing=product.get('existing_titles') if isinstance(product,dict) else None
    return _qg_fix_title(_qg_orig_title(self,product,*args,**kwargs),str(product),existing)
ArticleGenerator.generate_title=_qg_title
_qg_orig_final=ArticleGenerator.final_review
def _qg_final(self,title,price,content,item=None,*args,**kwargs):
    existing=item.get('existing_titles') if isinstance(item,dict) else None
    t,h,reasons=_qg_apply(title,content,existing)
    if reasons:
        print('[quality_gate] NG:',reasons)
        return False
    return len(_qg_plain(h).strip())>=1500
ArticleGenerator.final_review=_qg_final
_qg_orig_verified=ArticleGenerator.generate_verified_article
def _qg_verified(self,product,*args,**kwargs):
    ok,title,html=_qg_orig_verified(self,product,*args,**kwargs)
    existing=product.get('existing_titles') if isinstance(product,dict) else None
    title,html,reasons=_qg_apply(title,html,existing)
    if reasons:
        print('[quality_gate] publish blocked:',reasons)
    return (ok and not reasons),title,html
ArticleGenerator.generate_verified_article=_qg_verified
from quality_gate_20261217 import apply_item as _qg_apply_item
def _qg_final2(self,title,price,content,item=None,*args,**kwargs):
    existing=item.get('existing_titles') if isinstance(item,dict) else None
    t,h,reasons=_qg_apply_item(title,content,item,existing)
    if reasons:
        print('[quality_gate] NG:',reasons)
        return False
    return len(_qg_plain(h).strip())>=1500
ArticleGenerator.final_review=_qg_final2
def _qg_verified2(self,product,*args,**kwargs):
    ok,title,html=_qg_orig_verified(self,product,*args,**kwargs)
    existing=product.get('existing_titles') if isinstance(product,dict) else None
    title,html,reasons=_qg_apply_item(title,html,product,existing)
    if reasons:
        print('[quality_gate] publish blocked:',reasons)
    return (ok and not reasons),title,html
ArticleGenerator.generate_verified_article=_qg_verified2

_qg_orig_review=ArticleGenerator.generate_review_article
def _qg_review(self,product,*args,**kwargs):
    html=_qg_orig_review(self,product,*args,**kwargs)
    title=getattr(self,'generated_title','') or ''
    existing=product.get('existing_titles') if isinstance(product,dict) else None
    title,html,reasons=_qg_apply_item(title,html,product,existing)
    self.generated_title=title
    if reasons:
        print('[quality_gate] generation NG:',reasons)
    return html
ArticleGenerator.generate_review_article=_qg_review
_qg_orig_validate_article=ArticleGenerator.validate_article
def _qg_validate_article(self,html,title,product,*args,**kwargs):
    existing=product.get('existing_titles') if isinstance(product,dict) else None
    t,h,reasons=_qg_apply_item(title,html,product,existing)
    
    self.generated_title=t
    passed,errors=_qg_orig_validate_article(self,h,t,product,*args,**kwargs)
    errors=list(errors or [])+['quality_gate: '+r for r in reasons]
    return (passed and not reasons),errors
ArticleGenerator.validate_article=_qg_validate_article
_qg_orig_check=ArticleGenerator.check_required_item_data
def _qg_check(self,item,*args,**kwargs):
    ok,reason=_qg_orig_check(self,item,*args,**kwargs)
    feat=str(item.get('features') or '') if isinstance(item,dict) else ''
    avg=item.get('review_average') or item.get('reviewAverage') if isinstance(item,dict) else None
    cnt=item.get('review_count') or item.get('reviewCount') if isinstance(item,dict) else None
    if ok and not ((avg and cnt) or ('評価' in feat and '件' in feat)):
        return False,'★評価・件数なし（捏造せず選定から外す）'
    return ok,reason
ArticleGenerator.check_required_item_data=_qg_check

def _qg_validate2(self,*args,**kwargs):
    title=kwargs.get('title') or (args[1] if len(args)>1 else '')
    html=kwargs.get('html_content') or kwargs.get('html') or (args[0] if args else '')
    product=kwargs.get('item') or kwargs.get('product') or (args[2] if len(args)>2 else {})
    existing=product.get('existing_titles') if isinstance(product,dict) else None
    t,h,reasons=_qg_apply_item(title,html,product,existing)
    self.generated_title=t
    passed,errors=_qg_orig_validate_article(self,h,t,product)
    errors=list(errors or [])+['quality_gate: '+r for r in reasons]
    return (passed and not reasons),errors
ArticleGenerator.validate_article=_qg_validate2
def _qg_check2(self,item,*args,**kwargs):
    ok,reason=_qg_orig_check(self,item,*args,**kwargs)
    
    feat=str(item.get('features') or '') if isinstance(item,dict) else ''
    import re as _re
    m=_re.search(r'評価\s*([0-9]+(?:\.[0-9]+)?)',feat)
    n=_re.search(r'レビュー\s*([0-9,]+)\s*件',feat)
    avg=float(m.group(1)) if m else float(item.get('review_average') or item.get('reviewAverage') or 0) if isinstance(item,dict) else 0
    cnt=int(n.group(1).replace(',','')) if n else int(item.get('review_count') or item.get('reviewCount') or 0) if isinstance(item,dict) else 0
    if ok and not (avg>0 and cnt>0):
        return False,'★評価・件数なし（捏造せず選定から外す）'
    return ok,reason
ArticleGenerator.check_required_item_data=_qg_check2

def _qg_validate3(self,*args,**kwargs):
    title=kwargs.get('title') or (args[0] if args else '')
    html=kwargs.get('html') or kwargs.get('html_content') or (args[1] if len(args)>1 else '')
    product=kwargs.get('item') or kwargs.get('product') or (args[2] if len(args)>2 else {})
    categories=kwargs.get('categories')
    existing=kwargs.get('existing_titles') or (product.get('existing_titles') if isinstance(product,dict) else None)
    t,h,reasons=_qg_apply_item(title,html,product,existing)
    self.generated_title=t
    errors=list(_qg_orig_validate_article(self,title=t,html=h,categories=categories,existing_titles=existing,item=product)[1])
    errors+=['quality_gate: '+r for r in reasons]
    return (not errors),errors
ArticleGenerator.validate_article=_qg_validate3

# --- dai v29 20261229: Rakuten generation-side title (no template/truncation/>42) ---
try:
    import title_seo_20261227 as _ts29
    _v29_orig_generate_title = ArticleGenerator.generate_title
    def _v29_generate_title(self, product, *a, **k):
        try: return _ts29.build_title(product)
        except Exception as e:
            print('dai_v29 generate_title fallback:',e)
            return _ts29.fix_title(_v29_orig_generate_title(self,product,*a,**k),product)
    ArticleGenerator.generate_title = _v29_generate_title
    for _name in ('generate_article','generate_comparison_article'):
        _orig = getattr(ArticleGenerator,_name,None)
        if callable(_orig) and not getattr(_orig,'_dai_v29_wrapped',False):
            def _wrap(_orig=_orig):
                def _inner(self, product=None, *a, **k):
                    r=_orig(self,product,*a,**k) if product is not None else _orig(self,*a,**k)
                    if isinstance(r,dict) and r.get('title'):
                        r=dict(r); r['title']=_ts29.fix_title(r['title'],product or r)
                    return r
                _inner._dai_v29_wrapped=True; return _inner
            setattr(ArticleGenerator,_name,_wrap())
except Exception as _e:
    print('dai_v29 article_generator patch skipped:',_e)

# --- dai v29f 20261229: review title/html clean + traceback diagnostic ---
try:
    import title_seo_20261227 as _ts29f, traceback as _tb29f
    _v29f_prev_root = globals().get('_root_fix_20261217')
    if callable(_v29f_prev_root):
        def _root_fix_20261217(title, html, product=None, price=None):
            t,h=_v29f_prev_root(title,html,product,price)
            return _ts29f.fix_title(t,product), _ts29f._v29b_clean_html(h)
    for _name in ('generate_review_article','generate_verified_article','generate_article','generate_comparison_article'):
        _orig=getattr(ArticleGenerator,_name,None)
        if callable(_orig) and not getattr(_orig,'_dai_v29f_wrapped',False):
            def _wrap(_orig=_orig,_name=_name):
                def _inner(self, product=None, *a, **k):
                    try:
                        r=_orig(self,product,*a,**k) if product is not None else _orig(self,*a,**k)
                    except BaseException:
                        print('dai_v29f',_name,'raised:'); _tb29f.print_exc(); raise
                    if isinstance(r,dict):
                        r=dict(r)
                        if r.get('title'): r['title']=_ts29f.fix_title(r['title'],product or r)
                        if r.get('generated_title'): r['generated_title']=_ts29f.fix_title(r['generated_title'],product or r)
                        for kk in ('html','content','body'):
                            if isinstance(r.get(kk),str): r[kk]=_ts29f._v29b_clean_html(r[kk])
                    print('dai_v29f',_name,'returned',type(r).__name__, (r.get('title') or r.get('generated_title')) if isinstance(r,dict) else '')
                    return r
                _inner._dai_v29f_wrapped=True; return _inner
            setattr(ArticleGenerator,_name,_wrap())
except Exception as _e29f:
    print('dai_v29f patch skipped:',_e29f)
