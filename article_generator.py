import os
import re
import requests
import json
import time
import urllib.parse
from typing import Dict, Any, Optional, List

class ArticleGenerator:
    def __init__(self, model_id: str = ""):
        pass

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
        from quality_rules import category_for_title, BANNED_TITLE_PHRASES
        raw = product.get("title") or product.get("name") or ""
        kw = product.get("keyword") or ""
        cat = product.get("category") or category_for_title(raw + " " + kw)
        short = _re.sub(r"【[^】]*】|\[[^\]]*\]", "", raw)
        short = _re.split(r"[|｜/／]", short)[0].strip()
        short = _re.sub(r"[0-9,]+円.*$", "", short).strip()
        if len(short) > 30:
            short = short[:30].rstrip()
        noun = kw or cat
        hooks = [
            f"毎日の{noun}選び、もう迷いたくない人へ。「{short}」が選ばれる理由",
            f"「{short}」、使ってみて分かった{noun}の新しい当たり前",
            f"{noun}の不満はこれで終わり？「{short}」の実力を確かめた",
            f"地味にすごい{noun}。「{short}」が暮らしを変えるポイント",
            f"買う前に知りたい「{short}」の本音。向く人・向かない人を正直に",
            f"{noun}をもっとラクに。「{short}」で毎日の手間が減る理由",
            f"写真で気になった「{short}」。性能と使い勝手を掘り下げた",
            f"失敗したくない{noun}選び。「{short}」は本当に買いなのか",
            f"「{short}」が人気なのは偶然じゃない。{noun}の決め手を解説",
            f"朝のバタバタが変わる？「{short}」の使い勝手をチェック",
            f"{noun}の常識を疑ってみた。「{short}」という選択肢",
            f"長く使える{noun}を探して。「{short}」にたどり着いた理由",
        ]
        seed = int(hashlib.md5((raw + kw).encode()).hexdigest()[:8], 16)
        existing = existing_titles if isinstance(existing_titles, list) else (product.get('existing_titles') or [])
        for i in range(len(hooks)):
            t = hooks[(seed + i) % len(hooks)]
            if any(p in t for p in BANNED_TITLE_PHRASES):
                continue
            if _re.search(r"[0-9,]+円", t):
                continue
            from quality_rules import title_signature
            if any(title_signature(t) == title_signature(e) for e in existing if e):
                continue
            return t[:80]
        return hooks[seed % len(hooks)][:80]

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
        if mode == "amazon" and not amazon_url:
            q = _re.sub(r"【[^】]*】", "", title_raw)[:60]
            amazon_url = "https://www.amazon.co.jp/s?k=" + _quote(q) + "&tag=mattan0290c-22"
        cta_url = amazon_url if mode == "amazon" else rakuten_url
        cta_label = "Amazonでチェックする" if mode == "amazon" else "楽天市場でチェックする"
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
    - title: 価格・日付を入れない独自キャッチコピー。読者の悩み/変化/意外性で惹きつけ、文型は自由。中身と一致しない煽り禁止。商品が何か想像できること
    - 型番はiPad等、世代で性能が変わる電子機器の場合のみ。それ以外は書かない。取得日は書かない
    - conclusion: 向いている人と向いていない人を両方含む結論文
    - merits: 性能が良いと何が嬉しいかが伝わる具体的なメリット3つ（スペック羅列にしない）
    - demerits: 正直なデメリット2つ
    - compatibility: 設置/使用条件の注意点
    - spec_rows: [項目, 内容] の配列3〜5行。型番・取得日・価格の行は入れない
    - faq: 実際の質問と回答を3組。価格/送料、保証/返品、サイズ/設置確認など
    - summary: まとめ
    - 捏造禁止。分からない数値は書かない。「商品ページでご確認ください」のような逃げ文は禁止
    JSONキー: title, conclusion, merits, demerits, compatibility, spec_rows, faq, summary"""
        data = {}
        for gen in [self._generate_with_groq, self._generate_with_github_models, self._generate_with_gemini, self._generate_with_openrouter]:
            try:
                text = gen(prompt)
                if text:
                    import json as _json
                    m = _re.search(r'\{.*\}', text, _re.S)
                    data = _json.loads(m.group(0)) if m else {}
                    if data and data.get("conclusion"):
                        break
            except Exception as e:
                print(f"LLM error: {e}")
        if not data or not data.get("conclusion"):
            feat_text = "、".join([str(f) for f in feats[:3]]) if feats else (keyword or cat)
            data = {
                "title": "", "_fallback": True,
                "conclusion": f"{keyword or cat}を探している人、毎日の手間を減らしたい人に向いている一方、設置スペースや使い方の条件が合わない人には向いていない商品です。性能と価格のバランスを見て判断するのがおすすめです。",
                "merits": [f"{feat_text}という特徴が、毎日の使い勝手をラクにしてくれる", "操作や扱いがシンプルで、初めてでも迷いにくい", "価格に対して性能のバランスが良く、長く使いやすい"],
                "demerits": ["設置や保管にはある程度のスペースが必要", "細かい好みや条件によっては合わない場合がある"],
                "compatibility": "設置場所のサイズと使用環境を事前に測っておくと、届いてから困りません。電源や付属品の有無も合わせて確認しましょう。",
                "spec_rows": [["カテゴリー", cat], ["価格", price_label], ["特徴", feat_text[:60]]],
                "faq": [
                    {"q": "価格に送料は含まれますか？", "a": f"表示価格は{price_label}です。送料やポイント還元は販売ページの条件で変わるため、注文前に合計金額を確認してください。"},
                    {"q": "保証や返品はどうなっていますか？", "a": "初期不良や返品の条件は販売店ごとに異なります。注文前に保証期間と返品条件を確認しておくと安心です。"},
                    {"q": "サイズが合うか心配です", "a": "設置場所の幅・奥行き・高さを測り、商品サイズと比べてから注文するのが確実です。"},
                ],
                "summary": f"画像で気になり、価格に納得でき、性能が自分の使い方に合うなら、{keyword or cat}の有力な候補になります。デメリットも含めて検討してみてください。",
            }
        llm_title = (data.get("title") or "").strip()
        product["llm_failed"] = bool(data.get("_fallback")) or len(llm_title) < 12
        def _flat(v):
            import ast as _ast
            if isinstance(v, str):
                v = v.strip()
                if v.startswith("["):
                    try: v = _ast.literal_eval(v)
                    except Exception: return [v]
                else: return [v] if v else []
            out = []
            for x in (v or []):
                out.extend(_flat(x) if isinstance(x, str) and x.strip().startswith("[") else [str(x)])
            return [x for x in out if x and x.strip()]
        if llm_title and not _re.search(r"[0-9,]+円|20\\d\\d[-/年]", llm_title) and len(llm_title) >= 12:
            product["generated_title"] = llm_title[:80]
        def esc(s):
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
        def cta():
            if not cta_url:
                return ""
            return (f'<div style="text-align:center;margin:24px 0;">'
                    f'<a href="{esc(cta_url)}" target="_blank" rel="nofollow sponsored noopener" '
                    f'style="display:inline-block;background:#bf0000;color:#fff;padding:14px 32px;border-radius:8px;text-decoration:none;font-weight:bold;">{cta_label}</a></div>')
        parts = []
        parts.append('<p style="font-size:0.85em;color:#666;">PR</p>')
        if img:
            parts.append(f'<p style="text-align:center;"><img src="{esc(img)}" alt="{esc(title_raw[:60])}" style="max-width:100%;height:auto;border-radius:8px;"></p>')
        parts.append(f'<div style="background:#fff8e1;border:2px solid #f0c040;border-radius:8px;padding:16px;margin:16px 0;text-align:center;"><div style="font-weight:bold;">{esc(title_raw[:80])}</div>' + (f'<div style="color:#666;">{esc(brand)}</div>' if brand else "") + f'<div style="font-size:1.6em;font-weight:bold;color:#bf0000;">{esc(price_label)}</div></div>')
        parts.append(f"<h2>結論：向いている人・向いていない人</h2><p>{esc(data.get('conclusion'))}</p>")
        parts.append("<h2>性能・使い勝手：何が嬉しいのか</h2><ul>" + "".join(f"<li>{esc(m)}</li>" for m in merits if m) + "</ul>")
        parts.append(cta())
        parts.append("<h2>基本情報</h2><table>" + "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in spec_rows) + "</table>")
        parts.append("<h2>デメリット・注意点</h2><ul>" + "".join(f"<li>{esc(d)}</li>" for d in demerits if d) + "</ul>")
        if data.get("compatibility"):
            parts.append(f"<p>{esc(data.get('compatibility'))}</p>")
        parts.append(cta())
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

    def _generate_with_groq(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            return None
        
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "llama3-8b-8192"]
        sys_msg = "あなたはモノに並々ならぬこだわりを持つ個人ブロガーです。商品のスペック説明は最小限にし、この商品を導入したことで日常がどう劇的に変わったかというライフスタイルへの変化（ベネフィット）を、熱量と独自の視点で語ってください。他人事の解説調ではなく、書き手の顔が見える一人称の熱い語り口で執筆してください。指示されたルールを厳格に守り、日本語で前置き・後書きなしでブログ本文のみを出力してください。"
        
        for model in models:
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7
            }
            try:
                res = requests.post(url, headers=headers, json=payload, timeout=30)
                if res.status_code == 200:
                    text = res.json()["choices"][0]["message"]["content"]
                    if text and len(text.strip()) > 200:
                        return text.strip()
                else:
                    print(f"Groq API ({model}) status: {res.status_code}")
            except Exception as e:
                print(f"Groq API ({model}) error: {e}")
        return None

    def _generate_with_gemini(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return None
        
        for model_name in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-flash-latest", "gemini-3.5-flash"]:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            headers = {"Content-Type": "application/json"}
            payload = {
                "contents": [{
                    "parts": [{
                        "text": "あなたはモノに並々ならぬこだわりを持つ個人ブロガーです。商品のスペック説明は最小限にし、この商品を導入したことで日常がどう劇的に変わったかというライフスタイルへの変化（ベネフィット）を、熱量と独自の視点で語ってください。他人事の解説調ではなく、書き手の顔が見える一人称の熱い語り口で執筆してください。指示された厳格なルールと章構成を完全に守り、余計な挨拶や解説を一切含まないブログ本文のみを出力します。\n\n" + prompt
                    }]
                }],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 2000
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
                        return text
                else:
                    print(f"Gemini API ({model_name}) returned status {resp.status_code}: {resp.text[:100]}")
            except Exception as e:
                print(f"Gemini API ({model_name}) error: {e}")
        return None

    def _generate_with_github_models(self, prompt: str) -> Optional[str]:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            return None
        
        url = "https://models.inference.ai.azure.com/chat/completions"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": "あなたはモノに並々ならぬこだわりを持つ個人ブロガーです。商品のスペック説明は最小限にし、この商品を導入したことで日常がどう劇的に変わったかというライフスタイルへの変化（ベネフィット）を、熱量と独自の視点で語ってください。他人事の解説調ではなく、書き手の顔が見える一人称の熱い語り口で執筆してください。指示されたルールを厳格に守り、日本語で前置き・後書きなしでブログ本文のみを出力してください。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        if resp.status_code == 200:
            try:
                return resp.json()["choices"][0]["message"]["content"]
            except (KeyError, IndexError):
                return None
        else:
            print(f"GitHub Models API returned status {resp.status_code}: {resp.text}")
        return None

    def _generate_with_openrouter(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            return None
        
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "google/gemma-2-9b-it:free",
            "messages": [
                {"role": "system", "content": "あなたはモノに並々ならぬこだわりを持つ個人ブロガーです。商品のスペック説明は最小限にし、この商品を導入したことで日常がどう劇的に変わったかというライフスタイルへの変化（ベネフィット）を、熱量と独自の視点で語ってください。他人事の解説調ではなく、書き手の顔が見える一人称の熱い語り口で執筆してください。指示された厳格なルールを守り、余計な解説を一切含まない日本語ブログ本文のみを出力します。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            try:
                return data["choices"][0]["message"]["content"]
            except KeyError:
                return None
        else:
            print(f"OpenRouter API returned status {resp.status_code}: {resp.text}")
        return None

    def _generate_with_huggingface(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("HF_API_KEY") or os.environ.get("HF_TOKEN")
        if not api_key:
            return None
        
        model_id = "Qwen/Qwen2.5-72B-Instruct"
        url = f"https://api-inference.huggingface.co/models/{model_id}"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "inputs": f"<|im_start|>system\nあなたはモノに並々ならぬこだわりを持つ個人ブロガーです。商品のスペック説明は最小限にし、この商品を導入したことで日常がどう劇的に変わったかというライフスタイルへの変化（ベネフィット）を、熱量と独自の視点で語ってください。他人事の解説調ではなく、書き手の顔が見える一人称の熱い語り口で執筆してください。日本語で余計な前置きや後書きなしに、本文のみを出力します。<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n",
            "parameters": {
                "max_new_tokens": 1500,
                "temperature": 0.7
            }
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        if resp.status_code == 200:
            data = resp.json()
            try:
                text = data[0]["generated_text"]
                if "assistant\n" in text:
                    return text.split("assistant\n")[-1]
                return text
            except (KeyError, IndexError):
                return None
        else:
            print(f"Hugging Face API returned status {resp.status_code}: {resp.text}")
        return None


ALLOWED_CATEGORIES = ["生活家電","キッチン用品","収納・整理","掃除・洗濯","美容・健康","ガジェット","睡眠・寝具","ペット用品","旅行用品","子育て用品","暮らしの雑貨"]
BANNED_TITLE = ["購入前に知っておきたい","実用アイテム","スペック・デメリット・価格","のスペックと使い心地"]
def validate_quality(title, html, categories=None, existing_titles=None):
    from quality_rules import validate_quality as _vq
    return _vq(title, html, categories, existing_titles)
