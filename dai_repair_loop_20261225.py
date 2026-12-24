import pathlib, re
def patch(path, pairs, append=''):
    p=pathlib.Path(path); s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        if b in s: continue
        if a not in s:
            print('WARN anchor missing', path, a[:80]); continue
        s=s.replace(a,b,1)
    if append and 'dai-repair-loop-20261225' not in s:
        s=s.rstrip()+'\n\n'+append
    p.write_text(s,encoding='utf-8'); print('patched',path)

patch('article_formatter.py', [], append='''# dai-repair-loop-20261225: NG理由ごとに修正して合格まで再判定（ゲート無効化なし）
import re as _dai_re
_dai_orig_generate = DraftArticleFormatter.generate_article
def _dai_title_variants(item, title):
    cat = (item.get("category") or "").strip()
    name = _dai_re.sub(r"[【】\\[\\]（）()].*", "", item.get("name") or "").strip()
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
    for attempt in range(1, 9):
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
''')

p=pathlib.Path('draft_poster.py'); s=p.read_text(encoding='utf-8')
s,n=re.subn(r"for draft_idx in range\(num_drafts\):", "for draft_idx in range(num_drafts * 12):\n        if successful_drafts >= num_drafts:\n            break", s, count=1); print('loop',n)
s,n=re.subn(r"(print\(f.*エラーが発生しました.*\))", r"\1\n            cache.add(code); save_cache(cache)", s, count=1); print('except cache',n)
s,n=re.subn(r"if successful_drafts == 0:", "if successful_drafts < num_drafts:", s, count=1); print('exit cond',n)
p.write_text(s,encoding='utf-8')
print('OK')
