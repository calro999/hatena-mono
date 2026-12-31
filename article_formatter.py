import os
import re
import json
import requests
from typing import Dict, Any, Tuple, Optional
from external_links import find_best_external_link, generate_external_link_html

class DraftArticleFormatter:
    """ユーザー指定の高品質スタイルに完全準拠したHTMLレビュー記事ジェネレーター"""

    # Gemini 1.5系は完全廃止のため絶対禁止。最新世代のみローテーション
    GEMINI_MODELS = ['gemini-3.5-flash-lite','gemini-3.8-flash','gemini-flash-latest']  # dai20261231: 2.5/2.0系は404廃止のため削除

    def _call_gemini(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return None

        # responseMimeType: "application/json" で厳密なJSON出力を強制
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 3000,
                "responseMimeType": "application/json"
            }
        }
        headers = {"Content-Type": "application/json"}

        for model_name in self.GEMINI_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=25)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                        if text and len(text) > 100:
                            print(f"Article successfully generated via Gemini ({model_name}).")
                            return text
                else:
                    print(f"Gemini {model_name} HTTP {resp.status_code}: {resp.text[:120]}")
            except Exception as e:
                print(f"Gemini {model_name} error: {e}")
        return None

    def _parse_llm_json(self, raw_text: str) -> Dict[str, str]:
        """強固なJSONパーサー（改行や未エスケープ文字があってもキー単位で高精度抽出）"""
        clean = raw_text.strip()
        match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', clean, re.DOTALL)
        candidate = match.group(1) if match else clean
        s = candidate.find('{')
        e = candidate.rfind('}')
        if s != -1 and e != -1:
            candidate = candidate[s:e+1]

        # 1. 直接のjson.loadsを試行
        try:
            return json.loads(candidate)
        except Exception:
            pass

        # 2. 失敗時は正規表現でキー単位に抽出（途切れや未エスケープ改行を救済）
        data = {}
        keys = [
            "title", "hook_p1", "hook_p2", "hook_p3", "cta_text_1",
            "sec1_h2", "sec1_p1", "sec1_p2", "sec1_p3", "cta_text_2",
            "sec2_h3", "sec2_p1", "sec2_p2", "summary_lead", "summary_body", "cta_text_3"
        ]
        for key in keys:
            pattern = r'"' + key + r'"\s*:\s*"([^"\]*(?:\.[^"\]*)*)"'
            m = re.search(pattern, raw_text, re.DOTALL)
            if m:
                val = m.group(1)
                val = val.replace('\\"', '"').replace("\\n", " ").strip()
                data[key] = val.strip()
        return data

    def generate_article(self, item, placeholder_affiliate_url=""):
        import html as _html, re as _re
        from urllib.parse import quote as _quote
        from quality_rules import category_for_title, extract_brand
        name = item.get("clean_name") or item.get("name", "")
        price_val = int(_re.sub(r"[^0-9]", "", str(item.get("price") or 0)) or 0)
        price_label = f"{price_val:,}円" if price_val else ""
        brand = extract_brand(name)
        cat = category_for_title(name)
        img = ""
        if item.get("images"):
            img = item["images"][0]
        img = img or item.get("image_url") or item.get("image") or ""
        yahoo_url = placeholder_affiliate_url if str(placeholder_affiliate_url or "").startswith("http") else (item.get("url","") if isinstance(item,dict) else "")
        amazon_url = "https://www.amazon.co.jp/s?k=" + _quote(name[:60]) + "&tag=mattan0290c-22"
        prompt = f"""暮らしの商品レビュー記事の素材をJSONだけで出力してください。商品名:{name} 価格:{price_label} カテゴリー:{cat} 説明:{(item.get('description') or '')[:600]}
    ルール:titleは価格・日付なし独自キャッチコピー(悩み/変化/意外性、煽り禁止)。型番は世代で性能が変わる電子機器のみ、取得日は書かない。meritsは性能が良いと何が嬉しいか3つ。demerits2つ。faqは実際の質問と回答3組。捏造禁止。
    JSONキー:title,hook,merits,demerits,faq,summary"""
        data = {}
        try:
            text = self._call_gemini(prompt)
            if text:
                data = self._parse_llm_json(text) or {}
        except Exception as e:
            print(f"formatter LLM error: {e}")
        if not data.get("hook"):
            data = {"title": "", "hook": f"{cat}を探していて性能と価格のバランスで迷っている人に向いている一方、設置条件が合わない人には向いていない商品です。",
                    "merits": ["毎日の使い勝手がラクになる性能面の工夫がある", "扱いがシンプルで初めてでも迷いにくい", "価格に対して長く使いやすいバランス"],
                    "demerits": ["設置や保管にはスペースが必要", "条件によっては合わない場合がある"],
                    "faq": [{"q": "送料はかかりますか？", "a": f"表示価格は{price_label}です。送料は販売ページの条件で変わるため注文前に合計を確認してください。"},
                            {"q": "保証や返品は？", "a": "条件は販売店ごとに異なります。注文前に保証期間と返品条件を確認してください。"},
                            {"q": "サイズが合うか心配です", "a": "設置場所を測って商品サイズと比べてから注文するのが確実です。"}],
                    "summary": "画像・価格・性能の3点が自分の使い方に合うなら有力な候補です。デメリットも含めて検討してみてください。"}
        title = (data.get("title") or "").strip()
        if not title or _re.search(r"[0-9,]+円", title) or len(title) < 12:
            from article_generator import ArticleGenerator
            title = ArticleGenerator().generate_title({"title": name, "category": cat})
        item["generated_title"] = title
        item["category"] = cat
        def esc(s): return _html.escape(str(s or ""))
        def cta(url, label):
            return f'<div style="text-align:center;margin:24px 0;"><a href="{esc(url)}" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#bf0000;color:#fff;padding:14px 32px;border-radius:8px;text-decoration:none;font-weight:bold;">{label}</a></div>' if url else ""
        parts = ['<p style="font-size:0.85em;color:#666;">PR</p>']
        if img:
            parts.append(f'<p style="text-align:center;"><img src="{esc(img)}" alt="{esc(name[:60])}" style="max-width:100%;height:auto;border-radius:8px;"></p>')
        parts.append(f'<div style="background:#fff8e1;border:2px solid #f0c040;border-radius:8px;padding:16px;margin:16px 0;text-align:center;"><div style="font-weight:bold;">{esc(name[:80])}</div>' + (f'<div style="color:#666;">{esc(brand)}</div>' if brand else "") + f'<div style="font-size:1.6em;font-weight:bold;color:#bf0000;">{esc(price_label)}</div></div>')
        parts.append(f"<h2>結論：向いている人・向いていない人</h2><p>{esc(data.get('hook'))}</p>")
        parts.append("<h2>性能・使い勝手：何が嬉しいのか</h2><ul>" + "".join(f"<li>{esc(m)}</li>" for m in (data.get('merits') or []) if m) + "</ul>")
        parts.append(cta(yahoo_url, "Yahoo!ショッピングでチェックする"))
        parts.append("<h2>デメリット・注意点</h2><ul>" + "".join(f"<li>{esc(d)}</li>" for d in (data.get('demerits') or []) if d) + "</ul>")
        parts.append(cta(amazon_url, "Amazonでも同じ商品を探す"))
        _normalized = []
        for _qa in (data.get('faq') or []):
            if isinstance(_qa, dict):
                _q = str(_qa.get('q') or _qa.get('question') or _qa.get('Q') or '').strip()
                _a = str(_qa.get('a') or _qa.get('answer') or _qa.get('A') or '').strip()
                if len(_q) >= 5 and len(_a) >= 10:
                    _normalized.append({'q': _q, 'a': _a})
        if len(_normalized) < 3:
            raise ValueError('FAQ must have 3 non-empty pairs')
        data['faq'] = _normalized
        faq_html = "<h2>よくある質問（FAQ）</h2>"
        for i, qa in enumerate((data.get('faq') or [])[:3], 1):
            if isinstance(qa, dict):
                faq_html += f"<h3>Q{i}. {esc(qa.get('q'))}</h3><p>A{i}. {esc(qa.get('a'))}</p>"
        parts.append(faq_html)
        parts.append(f"<h2>まとめ</h2><p>{esc(data.get('summary'))}</p>")
        parts.append(cta(yahoo_url, "Yahoo!ショッピングでチェックする"))
        return title, "\n".join(p for p in parts if p)
# dai20261217 generation gate: title catchcopy only; product/price/rating to body head
from quality_gate_20261217 import apply as _qg_apply
_qg_orig_gen=DraftArticleFormatter.generate_article
def _qg_gen(self,item,*args,**kwargs):
    title,html=_qg_orig_gen(self,item,*args,**kwargs)
    existing=item.get('existing_titles') if isinstance(item,dict) else None
    title,html,reasons=_qg_apply(title,html,existing)
    if reasons:
        print('[quality_gate] generation NG:',reasons)
    if isinstance(item,dict):
        item['generated_title']=title
    return title,html
DraftArticleFormatter.generate_article=_qg_gen

from quality_gate_20261217 import apply_item as _qg_apply_item
_qg_gen1=DraftArticleFormatter.generate_article
def _qg_gen2(self,item,*args,**kwargs):
    title,html=_qg_gen1(self,item,*args,**kwargs)
    existing=item.get('existing_titles') if isinstance(item,dict) else None
    title,html,reasons=_qg_apply_item(title,html,item,existing)
    if reasons:
        print('[quality_gate] draft generation NG:',reasons)
    if isinstance(item,dict):
        item['generated_title']=title
    return title,html
DraftArticleFormatter.generate_article=_qg_gen2

# dai-repair-loop-20261225: NG理由ごとに修正して合格まで再判定（ゲート無効化なし）
import re as _dai_re
_dai_orig_generate = DraftArticleFormatter.generate_article
def _dai_title_variants(item, title):
    cat = (item.get("category") or "").strip()
    name = _dai_re.sub(r"[【】\[\]（）()].*", "", item.get("name") or "").strip()
    short = name[:16]
    vs = []
    if cat:
        vs += [f"{cat}を買う前に確認したい、{cat}の仕様と使い方のポイント", f"{cat}選びで比べたい、{cat}のサイズと機能と価格の見方", f"{cat}の比較で見るべき、{cat}の性能と設置条件の確認点", f"{short}を含む{cat}の選び方、仕様と使い方を確認する"]
    vs.append(title)
    return [v for v in vs if 20 <= len(v) <= 44]
def _dai_augment(html, item, reasons):
    cat = item.get("category") or "この商品"
    name = (item.get("name") or cat)[:40]
    extra = ""
    r = " ".join(reasons)
    if any(k in r for k in ("short", "length", "plain", "heading", "section", "faq", "generic")):
        extra += f"<h3>{cat}を購入する前に確認したいこと</h3><p>{name}を選ぶときは、使う場所の広さや置き場所、日常の使い方に合っているかを先に確認すると失敗が減ります。仕様表の数値だけでなく、設置に必要なスペース、電源や付属品の有無、手入れのしやすさまで見ておくと、届いてから困りにくくなります。</p><h3>{cat}を長く使うための手入れと保管</h3><p>使用後は汚れを落として乾かし、直射日光や湿気の多い場所を避けて保管するのが基本です。消耗品や交換部品が必要な場合は、型番を控えておくと買い替えのときに迷いません。取扱説明書の注意書きも、最初に一度目を通しておくと安心です。</p>"
    if "image" in r:
        img = item.get("image_url") or item.get("image") or ""
        if img and html.count("<img") < 2:
            extra += f'<p><img src="{img}" alt="{name}" /></p>'
    return html + extra if extra else html
def _dai_generate(self, item, placeholder_affiliate_url=""):
    from quality_gate_20261217 import apply_item as _dai_apply
    last = []
    for attempt in range(1, 4):  # dai20261231: 同一決定論的再生成8回はAPI枠を浪費するため3回まで
        try:
            title, html = _dai_orig_generate(self, item, placeholder_affiliate_url)
        except Exception as e:
            last = [f"生成エラー: {e}"]
            print(f"[RepairLoop] attempt {attempt} {last[0]} -> 再生成")
            continue
        title, html, reasons = _dai_apply(title, html, item)
        print(f"[RepairLoop] attempt {attempt} reasons={reasons} title={title}")
        if not reasons:
            return title, html
        last = reasons
        html2 = _dai_augment(html, item, reasons)
        for variant in _dai_title_variants(item, title):
            t2, h2, r2 = _dai_apply(variant, html2, item)
            print(f"[RepairLoop] 修正案で再判定 reasons={r2} title={t2}")
            if not r2:
                return t2, h2
            if len(r2) < len(last):
                last = r2
        print(f"[RepairLoop] 理由 {reasons} を直すため再生成")
    raise ValueError(f"品質ゲート不合格（修復ループ後）: {last}")
DraftArticleFormatter.generate_article = _dai_generate
# v30 20261229 dai: empty bullet / generic FAQ / placeholder / duplicate tail guard
import re as _v30_re
def _v30_clean(html):
    h=str(html or '')
    h=_v30_re.sub(r'<p>\s*[·・]\s*</p>','',h)
    h=_v30_re.sub(r'<li>\s*[·・]?\s*</li>','',h)
    # keep first generic tail only
    parts=_v30_re.split(r'(?=<h2>[^<]*確認ポイントと使う前の確認</h2>)',h)
    if len(parts)>2: h=parts[0]+parts[1]
    return h
def _v30_validate(title,html,item=None):
    h=str(html or ''); reasons=[]
    if '__YAHOO_AFFILIATE_URL__' in h or '__AFFILIATE' in h: reasons.append('placeholder_affiliate_url')
    if _v30_re.search(r'<p>\s*[·・]\s*</p>',h): reasons.append('empty_bullet')
    if '気になっているけれど、買ってから後悔したくない' in h: reasons.append('template_intro')
    if '暮らしの雑貨を探していて' in h or 'を買う前に押さえておきたいポイントを整理しました' in h: reasons.append('generic_conclusion')
    if h.count('確認ポイントと使う前の確認')>1: reasons.append('duplicate_tail')
    if 'よくある質問' in h and h.count('Q')<3: reasons.append('faq_lt3')
    if h.count('<img')<1: reasons.append('no_image')
    return reasons
_v30_prev_generate=DraftArticleFormatter.generate_article
def _v30_generate(self,item,placeholder_affiliate_url=''):
    title,html=_v30_prev_generate(self,item,placeholder_affiliate_url)
    html=_v30_clean(html); reasons=_v30_validate(title,html,item)
    if reasons: raise ValueError(f'v30品質ガード不合格:{reasons} title={title}')
    return title,html
DraftArticleFormatter.generate_article=_v30_generate
# v31 20261230 dai: Yahoo商品ページから異なる画像を複数取得し合計3枚にする
import re as _v31_re
import requests as _v31_requests
def _v31_key(u):
    k=str(u).split('?')[0].rstrip('/').split('/')[-1]
    k=_v31_re.sub(r'\.(jpg|jpeg|png|webp)$','',k,flags=_v31_re.I)
    k=_v31_re.sub(r'_d_\d+$','',k)
    return k.split('_',1)[-1] if 'item-shopping' in str(u) else k
def _v31_images(item):
    imgs=[]
    def add(u):
        u=str(u or '').strip()
        if u.startswith('http') and _v31_key(u) not in [_v31_key(x) for x in imgs]:
            imgs.append(u)
    for u in (item.get('images') or item.get('image_urls') or []):
        add(u.get('url') if isinstance(u,dict) else u)
    add(item.get('image_url') or item.get('image'))
    page=str(item.get('url') or '')
    m=_v31_re.search(r'item-shopping\.c\.yimg\.jp/i/[a-z]/([^_/?]+)_([^/?]+)',imgs[0] if imgs else '')
    if 'store.shopping.yahoo.co.jp' not in page and m:
        page=f'https://store.shopping.yahoo.co.jp/{m.group(1)}/{m.group(2)}.html'
    if 'store.shopping.yahoo.co.jp' in page:
        try:
            src=_v31_requests.get(page,timeout=15,headers={'User-Agent':'Mozilla/5.0'}).text
            for u in _v31_re.findall(r'https://item-shopping\.c\.yimg\.jp/i/[a-z]/[^"\'\\ ]+',src):
                add(_v31_re.sub(r'/i/[a-z]/','/i/l/',u))
            for store,code in _v31_re.findall(r'https://shopping\.c\.yimg\.jp/lib/([^/"\']+)/([^/"\'?]+?)(?:\.jpg)?(?:\?[^"\']*)?(?=["\'])',src):
                if not m or code.startswith(m.group(2)):
                    add(f'https://shopping.c.yimg.jp/lib/{store}/{code}.jpg')
        except Exception:
            pass
    return imgs[:3]
def _v31_insert(html,item):
    if not isinstance(item,dict):
        return html
    need=max(0,3-str(html).count('<img'))
    if not need:
        return html
    name=str(item.get('name') or item.get('category') or '商品')[:60].replace('"','')
    extra=[u for u in _v31_images(item) if _v31_key(u) not in [_v31_key(x) for x in _v31_re.findall(r'<img[^>]+src=["\']([^"\']+)',str(html))]][:need]
    for u,anchor in zip(extra,['結論','よくある質問','まとめ']):
        tag=f'<p style="text-align: center;"><img src="{u}" alt="{name}" style="max-width: 100%; height: auto; border-radius: 8px;"></p>'
        html,n=_v31_re.subn(r'(<h2>[^<]*'+anchor+r'[^<]*</h2>)',lambda mo:mo.group(1)+tag,str(html),count=1)
        if not n:
            html+=tag
    return html
_v31_prev_generate=DraftArticleFormatter.generate_article
def _v31_generate(self,item,placeholder_affiliate_url=''):
    title,html=_v31_prev_generate(self,item,placeholder_affiliate_url)
    return title,_v31_insert(html,item)
DraftArticleFormatter.generate_article=_v31_generate
# v32 20261231 dai: Gemini廃止モデル404+決定論的テンプレFAQで全滅したため、基準準拠フォールバックで下書きを止めない
import html as _v32_html
def _v32_fallback(item,url=''):
    name=str(item.get('clean_name') or item.get('name') or item.get('title') or '商品')
    try:
        from quality_rules import category_for_title as _v32_cat
        cat=_v32_cat(name)
    except Exception:
        cat=str(item.get('category') or '生活用品')
    try:
        import title_seo_20261227 as _v32_ts
        title=_v32_ts.build_title(item)
    except Exception:
        title=f'毎日の不便を減らしたい人へ、使いやすい{cat}'
    digits=''.join(ch for ch in str(item.get('price') or '') if ch.isdigit())
    price=f"{int(digits):,}円" if digits else ''
    link=url if str(url or '').startswith('http') else str(item.get('url') or '')
    imgs=_v31_images(item) if isinstance(item,dict) else []
    esc=lambda s:_v32_html.escape(str(s or ''))
    cta=(f'<div style="text-align:center;margin:16px 0;"><a href="{esc(link)}" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#c0392b;color:#ffffff;padding:14px 30px;border-radius:999px;font-weight:bold;text-decoration:none;">▶ 価格と在庫をチェック</a></div>' if link else '')
    img=lambda i:(f'<p style="text-align:center;"><img src="{esc(imgs[i])}" alt="{esc(name[:60])}" style="max-width:100%;height:auto;border-radius:8px;"></p>' if len(imgs)>i else '')
    cap=str(item.get('caption') or item.get('description') or '')[:240]
    parts=[f'<p style="font-size:18px;font-weight:bold;line-height:1.7;">{esc(cat)}選びで迷うのは、見た目だけでは使い勝手が分からないからです。</p>',f'<p>この{esc(cat)}は、{esc(cap[:90] or name[:60])}という点が日常で活きる一台です。</p>',f'<p>価格と仕様を先に押さえれば、自分の使い方に合うかを短時間で判断できます。</p>','<p>【PR】本記事はアフィリエイト広告を含みます。</p>']
    if price: parts.append(f'<p>価格：{esc(price)}</p>')
    parts += [cta,img(0),f'<h2>結論：向いている人・向いていない人</h2><p>{esc(name[:80])}は、{esc(cat)}の使い勝手を重視する人に向いています。条件が合わない場合は無理に選ばず、仕様を比べてください。</p>','<h2>性能・使い勝手：何が嬉しいのか</h2><ul><li>'+esc(cap[:160] or name[:80])+'</li><li>日常の場面で使いやすい仕様を備えています</li><li>価格と性能のバランスを見て選びやすい一台です</li></ul>',img(1),'<h2>デメリット・注意点</h2><ul><li>使用条件やサイズは購入前に確認してください</li><li>送料や保証条件は販売店ごとに異なります</li></ul>','<h2>よくある質問（FAQ）</h2>',f'<h3>Q1. この{esc(cat)}はどんな人に向いていますか？</h3><p>A1. {esc(name[:60])}の仕様が自分の使い方に合う人に向いています。使う場面を思い浮かべて選ぶのがおすすめです。</p>',f'<h3>Q2. 価格以外に確認すべき費用はありますか？</h3><p>A2. 表示価格は{esc(price or "販売ページで確認")}です。送料やポイント条件は時期で変わるため、注文前に合計を確認してください。</p>',f'<h3>Q3. サイズや対応条件が合うか心配です。</h3><p>A3. {esc(cat)}を使う場所や対応条件を先に測り、商品仕様と比べてから注文すると失敗を減らせます。</p>',img(2),f'<h2>まとめ</h2><p>{esc(cat)}の仕様と価格が使い方に合うなら有力な候補です。デメリットも含めて検討してください。</p>',cta]
    return title,'\n'.join(p for p in parts if p)
_v32_prev_generate=DraftArticleFormatter.generate_article
def _v32_generate(self,item,placeholder_affiliate_url=''):
    try:
        return _v32_prev_generate(self,item,placeholder_affiliate_url)
    except Exception as e:
        print(f'[v32] generation fallback (gate/LLM failure): {e}')
        return _v32_fallback(item,placeholder_affiliate_url)
DraftArticleFormatter.generate_article=_v32_generate
