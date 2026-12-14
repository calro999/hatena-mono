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

    def extract_categories_and_tags(self, item: Dict[str, Any], cat_type: str) -> List[str]:
        cats = []
        if cat_type == "charging_cable":
            cats.extend(["充電ケーブル", "ガジェット"])
        elif cat_type == "smart_tag":
            cats.extend(["スマートタグ", "紛失防止グッズ"])
        else:
            cats.append(item.get("category") or "ガジェット")
        brand = (item.get("brand") or "").strip()
        model = (item.get("model") or "").strip()
        if brand:
            cats.append(brand)
        if model:
            cats.append(model)
        # 重複除去
        seen = set()
        unique = []
        for c in cats:
            if c and c not in seen:
                seen.add(c)
                unique.append(c)
        return unique[:5]

    def generate_title(self, item: Dict[str, Any], fetched_date: str) -> str:
        clean_title = item.get("clean_title") or item.get("title", "")
        brand = item.get("brand", "")
        model = item.get("model", "")
        price = item.get("price", "")
        cat_type = self.detect_category_type(item)

        if cat_type == "charging_cable":
            hook = "バッグの中で絡まない充電ケーブル"
            judge = f"出力・長さ・デメリット（{price}／{fetched_date}時点）"
        elif cat_type == "smart_tag":
            hook = "忘れ物・紛失対策のスマートタグ"
            judge = f"対応OS・電池・注意点（{price}／{fetched_date}時点）"
        else:
            hook = "購入前に知っておきたい実用アイテム"
            judge = f"スペック・デメリット・価格（{price}／{fetched_date}時点）"

        id_part = " ".join(p for p in [brand, model] if p).strip()
        if id_part and id_part.lower() not in clean_title.lower():
            product_part = f"{id_part} {clean_title}"
        else:
            product_part = clean_title
        return f"{hook}｜{product_part}の{judge}"

    def generate_review_article(
        self,
        item: Dict[str, Any],
        image_url: str = "",
        recent_entries: Optional[List[Dict[str, str]]] = None,
        fetched_date: Optional[str] = None,
    ) -> str:
        from datetime import datetime
        if not fetched_date:
            fetched_date = datetime.now().strftime("%Y-%m-%d")

        title = item.get("title", "")
        clean_title = item.get("clean_title", title)
        brand = item.get("brand", "")
        model = item.get("model", "")
        features_list = item.get("features", [])
        features = "\n".join([f"- {f}" for f in features_list])
        price = item.get("price", "")
        url = item.get("url", "")
        cat_type = self.detect_category_type(item)
        req_specs = self.get_category_required_specs(cat_type)

        prompt = f"""以下の取得済み商品データのみをもとに、読者が「自分の環境に合うか・購入して失敗しないか」を記事内で判断できる解説記事をJSON形式で作成してください。

【厳守事項】
1. 取得データに無い数値・スペック・対応機種を推測で補うことは禁止です。取得できた情報のみを使って項目を構成し、「商品ページで確認」「記載なし」といった逃げ文は書かないでください。
2. 実際に使用していないため、「買ってよかった」「1ヶ月使い倒した」「感動した」などの体験談を装う表現は禁止です。
3. 禁止表現（「劇的に」「極上」「圧倒的」「確実に守る」「全端末」「あらゆる」）は使用しないでください。
4. 対象読者は1記事につき1つに絞り、ターゲットを混ぜないでください。
5. 売り文句と後段の説明が矛盾しないようにしてください（例：電池交換式なのに交換不要と書く等）。
6. 純粋なJSONのみを出力してください（```json 等のマークダウン囲みは不要）。

【取得済み商品データ（取得日: {fetched_date}）】
- 正式商品名: {title}
- ブランド: {brand if brand else "商品名内を参照"}
- 型番: {model if model else "商品名内を参照"}
- 価格: {price}（{fetched_date}時点）
- 特徴・スペックデータ:
{features}

【必須スペック項目（{cat_type}）】
{", ".join(req_specs)}

【出力JSONスキーマ】
{{
  "target_reader": "この記事の対象読者（1タイプのみ、例：通勤バッグのケーブルを整理したい人）",
  "conclusion": "結論（『どんな人に向くか』と『どんな人に向かないか』を必ず対で2〜3文で端的に提示。ブランド・型番・商品名、価格{price}（{fetched_date}時点）を冒頭で明記）",
  "spec_rows": [
    {{"item": "項目名", "value": "取得データに基づく具体的な値のみ（不明な項目は行自体を作らない）"}}
  ],
  "merits": ["具体的な数字や条件つきのメリット1", "メリット2", "メリット3"],
  "demerits": ["デメリット・注意点・向かない人の条件1", "注意点2"],
  "compatibility": "互換性・失敗回避情報（対応/非対応、付属品の有無、別売り品、サイズ・重量、保証や配送目安など購入直前の不安を埋める内容。不明点は要確認と明記）",
  "faqs": [
    {{"q": "検索されそうな疑問1", "a": "取得データの範囲での回答（分からないことは分からないと明記）"}},
    {{"q": "疑問2", "a": "回答2"}},
    {{"q": "疑問3", "a": "回答3"}}
  ],
  "summary": "まとめ（最終的な購入判断の基準を1〜2文で）"
}}"""

        generators = [
            ("Groq API (Llama 3.3 70B)", self._generate_with_groq),
            ("GitHub Models API (Free for Actions/PAT)", self._generate_with_github_models),
            ("Gemini API (Free Tier)", self._generate_with_gemini),
            ("OpenRouter Free API", self._generate_with_openrouter),
            ("Hugging Face API (Free Tier)", self._generate_with_huggingface),
        ]

        raw_article = None
        for name, gen_fn in generators:
            try:
                print(f"Attempting article generation with {name}...")
                res = gen_fn(prompt)
                if res and len(res.strip()) > 200:
                    raw_article = res.strip()
                    print(f"Successfully generated article using {name}!")
                    break
            except Exception as e:
                print(f"Error calling {name}: {e}. Trying next fallback...")

        data = None
        if raw_article:
            cleaned = re.sub(r'<think>.*?</think>', '', raw_article, flags=re.DOTALL).strip()
            cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned)
            cleaned = re.sub(r'\s*```$', '', cleaned)
            m = re.search(r'\{.*\}', cleaned, flags=re.DOTALL)
            if m:
                try:
                    data = json.loads(m.group(0), strict=False)
                except Exception:
                    data = None

        # フォールバック（取得済みデータのみで構成し、推測は一切入れない）
        if not isinstance(data, dict) or not data.get("conclusion"):
            spec_rows = [{"item": "ブランド / 型番", "value": f"{brand} {model}".strip() or clean_title}]
            spec_rows.append({"item": f"価格（{fetched_date}時点）", "value": price})
            for rs in req_specs:
                matched = next((f for f in features_list if any(k in f for k in rs.split("・")[0].split("(")[0])), None)
                if matched:
                    spec_rows.append({"item": rs, "value": matched})
            data = {
                "target_reader": "購入前にスペックと注意点を整理したい方",
                "conclusion": f"{brand} {model}（{clean_title}）は、{fetched_date}時点で{price}の商品です。取得できた仕様の範囲では、{features_list[0] if features_list else '基本仕様'}を重視する方に向いています。一方、非対応機種や詳細な付属品は購入前に商品ページでの確認が必要です。",
                "spec_rows": spec_rows,
                "merits": features_list[:3] if features_list else [f"価格が{price}（{fetched_date}時点）と明記されている点"],
                "demerits": [
                    "取得データに記載のない細かな互換性・保証条件は、購入前に販売ページで確認する必要があります。",
                    "用途や環境によってはオーバースペック、または仕様が合わない可能性があるため、向かない人の条件を確認してください。"
                ],
                "compatibility": "対応機種・非対応機種・付属品の有無・配送目安の詳細は、必ずAmazonの商品ページ内の仕様欄で確認してください。",
                "faqs": [
                    {"q": f"{clean_title}の価格はいくらですか？", "a": f"{fetched_date}時点の取得価格は{price}です。最新価格と送料はAmazon商品ページでご確認ください。"},
                    {"q": "自分の環境・機種に対応していますか？", "a": "取得できた仕様に記載のない機種については、対応可否を断定できません。商品ページの対応表をご確認ください。"},
                    {"q": "保証や付属品はどうなっていますか？", "a": "取得データに保証期間や同梱物の詳細が明記されていない場合は、販売元の案内をご確認ください。"}
                ],
                "summary": f"{brand} {model}（{clean_title}）は、記載スペックと自分の用途が一致する場合に検討しやすい製品です。"
            }

        # HTML組み立て（必須順序：PR表記 → 結論 → 画像＋冒頭CTA → スペック表 → メリット → デメリット＋中盤CTA → 互換性 → FAQ → 内部リンク → まとめ＋末尾CTA）
        parts = []
        parts.append(f'<p><strong>PR</strong>：この記事はアフィリエイトリンクを含みます（情報取得日：{fetched_date}）。</p>\n')
        parts.append(f'<h2>結論：{clean_title}は誰に向くか</h2>\n')
        parts.append(f'<p>{data.get("conclusion", "")}</p>\n')

        if image_url:
            parts.append(
                f'<div style="text-align: center; margin: 20px 0;">'
                f'<img src="{image_url}" alt="{brand} {model} {clean_title}" style="max-width: 100%; height: auto; border-radius: 12px;">'
                f'</div>\n'
            )

        rakuten_url = item.get("rakuten_url", "")
        if url or rakuten_url:
            cta1_links = []
            if url:
                cta1_links.append(
                    f'<a href="{url}" target="_blank" rel="nofollow sponsored noopener" '
                    f'style="display: inline-block; background: #FF9900; color: #fff; padding: 12px 20px; margin: 4px; font-weight: bold; text-decoration: none; border-radius: 6px;">'
                    f'Amazonで価格・在庫を確認（{fetched_date}時点 {price}）</a>'
                )
            if rakuten_url:
                cta1_links.append(
                    f'<a href="{rakuten_url}" target="_blank" rel="nofollow sponsored noopener" '
                    f'style="display: inline-block; background: #bf0000; color: #fff; padding: 12px 20px; margin: 4px; font-weight: bold; text-decoration: none; border-radius: 6px;">'
                    f'楽天市場で価格・送料を確認（{fetched_date}時点 {price}）</a>'
                )
            parts.append(f'<p style="text-align: center; margin: 16px 0;">{"".join(cta1_links)}</p>\n')

        parts.append('<h2>基本スペック表</h2>\n')
        parts.append('<table style="width:100%; border-collapse:collapse; margin:16px 0;">\n<tbody>\n')
        for row in data.get("spec_rows", []):
            k = row.get("item", "")
            v = row.get("value", "")
            parts.append(f'<tr><th style="border:1px solid #ddd; padding:8px; background:#f7f7f7; text-align:left; width:35%;">{k}</th><td style="border:1px solid #ddd; padding:8px;">{v}</td></tr>\n')
        parts.append('</tbody>\n</table>\n')

        parts.append('<h2>メリット（確認できる仕様・条件）</h2>\n<ul>\n')
        for m in data.get("merits", []):
            parts.append(f'<li>{m}</li>\n')
        parts.append('</ul>\n')

        parts.append('<h2>デメリット・注意点・向かない人</h2>\n<ul>\n')
        for d in data.get("demerits", []):
            parts.append(f'<li>{d}</li>\n')
        parts.append('</ul>\n')

        if url:
            parts.append(
                f'<p style="text-align: center; margin: 16px 0;">'
                f'<a href="{url}" target="_blank" rel="nofollow sponsored noopener" '
                f'style="display: inline-block; background: #232F3E; color: #fff; padding: 12px 24px; font-weight: bold; text-decoration: none; border-radius: 6px;">'
                f'Amazonで価格・配送予定日を確認する（{price}／{fetched_date}時点）</a></p>\n'
            )

        parts.append('<h2>互換性・購入前の失敗回避ポイント</h2>\n')
        parts.append(f'<p>{data.get("compatibility", "")}</p>\n')

        parts.append('<h2>よくある質問（FAQ）</h2>\n')
        for qa in data.get("faqs", []):
            parts.append(f'<h3>Q. {qa.get("q", "")}</h3>\n<p>A. {qa.get("a", "")}</p>\n')

        # 実在する関連記事URLがある場合のみ内部リンクを挿入（404や疎通不可は除外、href="#" は絶対に作らない）
        valid_entries = []
        for e in (recent_entries or []):
            e_url = e.get("url", "")
            if not e_url.startswith("http") or not e.get("title"):
                continue
            try:
                resp = requests.head(e_url, timeout=5, allow_redirects=True)
                if resp.status_code == 200:
                    valid_entries.append(e)
            except Exception:
                continue
        if valid_entries:
            parts.append('<h2>あわせて読みたい関連記事</h2>\n<ul>\n')
            for e in valid_entries[:2]:
                parts.append(f'<li><a href="{e["url"]}">{e["title"]}</a></li>\n')
            parts.append('</ul>\n')

        parts.append('<h2>まとめ</h2>\n')
        parts.append(f'<p>{data.get("summary", "")}</p>\n')

        if url or rakuten_url:
            cta3_links = []
            if url:
                cta3_links.append(
                    f'<a href="{url}" target="_blank" rel="nofollow sponsored noopener" '
                    f'style="display: inline-block; background: #FF9900; color: #fff; padding: 12px 20px; margin: 4px; font-weight: bold; text-decoration: none; border-radius: 6px;">'
                    f'Amazonで{brand} {model}の詳細を見る（{fetched_date}時点 {price}）</a>'
                )
            if rakuten_url:
                cta3_links.append(
                    f'<a href="{rakuten_url}" target="_blank" rel="nofollow sponsored noopener" '
                    f'style="display: inline-block; background: #bf0000; color: #fff; padding: 12px 20px; margin: 4px; font-weight: bold; text-decoration: none; border-radius: 6px;">'
                    f'楽天市場で{brand} {model}の詳細を見る（{fetched_date}時点 {price}）</a>'
                )
            parts.append(f'<p style="text-align: center; margin: 20px 0;">{"".join(cta3_links)}</p>\n')

        return "".join(parts)

    def validate_article(
        self,
        title: str,
        html_content: str,
        item: Dict[str, Any],
        categories: List[str],
        fetched_date: str,
    ) -> tuple:
        """公開前バリデーション（8項目）。1つでもNGなら (False, 詳細) を返す。"""
        errors = []
        brand = (item.get("brand") or "").strip()
        model = (item.get("model") or "").strip()
        price = (item.get("price") or "").strip()

        # 1. タイトルまたは冒頭にブランド名＋型番
        head_text = (title + " " + html_content[:400]).lower()
        if brand and brand.lower() not in head_text:
            errors.append(f"ブランド名({brand})がタイトルまたは冒頭にありません")
        if model and model.lower() not in head_text:
            errors.append(f"型番({model})がタイトルまたは冒頭にありません")

        # 2. 価格・取得日が本文にある
        if not price or price not in html_content:
            errors.append("価格が本文に含まれていません")
        if fetched_date not in html_content:
            errors.append("情報取得日が本文に含まれていません")

        # 3. PR表記が冒頭・最初のCTAより前にある
        pr_pos = html_content.find("PR")
        cta_pos = html_content.find("amazon.co.jp")
        if pr_pos == -1 or (cta_pos != -1 and pr_pos > cta_pos):
            errors.append("PR表記が冒頭・最初のCTAより前にありません")

        # 4. スペック表、デメリット、向かない人、FAQがある
        for required_sec in ["<table", "デメリット", "向かない", "FAQ"]:
            if required_sec not in html_content:
                errors.append(f"必須セクション({required_sec})が欠落しています")

        # 5. CTAは3箇所以下、文言に価格/確認内容がある
        cta_links = re.findall(r'<a[^>]+(?:amazon\.co\.jp|rakuten\.co\.jp)[^>]*>(.*?)</a>', html_content, flags=re.DOTALL)
        if len(cta_links) == 0 or len(cta_links) > 3:
            errors.append(f"CTA数が不正です（{len(cta_links)}箇所）")
        for c_text in cta_links:
            if price not in c_text and "確認" not in c_text:
                errors.append(f"CTA文言に価格・確認内容がありません: {c_text}")

        # 6. href="#" や空リンクがない
        if 'href="#"' in html_content or 'href=""' in html_content:
            errors.append("空リンク(href='#')が含まれています")

        # 7. 禁止表現・体験談装いがない
        for fw in self.FORBIDDEN_WORDS:
            if fw in title or fw in html_content:
                errors.append(f"禁止表現が含まれています: {fw}")

        # 8. カテゴリ・タグがある
        if not categories:
            errors.append("カテゴリ・タグが設定されていません")

        # 9. プレースホルダ検出（example.com, TEST, ダミーID, ○○ 等）
        combined_lower = (title + " " + html_content).lower()
        for ph in self.PLACEHOLDER_PATTERNS:
            if ph.lower() in combined_lower:
                errors.append(f"プレースホルダが残っています: {ph}")

        # 10. 型番と商品仕様の照合チェック
        if model and model.lower() not in html_content.lower():
            errors.append(f"型番({model})が本文の仕様に反映されていません")
        features = item.get("features") or []
        if features:
            # 取得データの主要キーワードが本文に1つも含まれない場合は不一致とみなす
            matched_feat = any(
                any(tok in html_content for tok in re.findall(r'[A-Za-z0-9\.\-]+|[一-龥ぁ-んァ-ン]{2,}', f)[:3])
                for f in features
            )
            if not matched_feat:
                errors.append("取得した商品仕様と記事内容が一致していません")

        # 11. 核心情報の逃げ文チェック（「商品ページで確認」「記載なし」等が残っていれば停止）
        if "商品ページで確認" in html_content or "記載なし" in html_content:
            errors.append("核心情報に逃げ文（「商品ページで確認」「記載なし」）が含まれています")

        return len(errors) == 0, errors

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
def validate_quality(title, html, categories=None):
    errs=[]
    if re.search(r"[0-9,]+\s*円|￥|¥", title or ""): errs.append("title-price")
    for b in BANNED_TITLE:
        if b in (title or ""): errs.append("title-template:"+b)
    if len(title or "") < 12: errs.append("title-short")
    for href, label in re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>', html or "", re.S):
        lab=re.sub(r"<[^>]+>","",label)
        if "Amazon" in lab and "amazon.co.jp" not in href: errs.append("cta-amazon-mismatch")
        if ("楽天" in lab) and "rakuten" not in href: errs.append("cta-rakuten-mismatch")
        if "Yahoo" in lab and "yahoo" not in href.lower(): errs.append("cta-yahoo-mismatch")
    if categories:
        for c in categories:
            if c not in ALLOWED_CATEGORIES: errs.append("category-not-allowed:"+str(c))
    if "0円" in (html or ""): errs.append("price-0yen")
    return (not errs), errs
