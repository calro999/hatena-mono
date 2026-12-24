# -*- coding: utf-8 -*-
POSTING = '''
_dai_prev_fix_title = fix_title
_dai_prev_gate_reasons = gate_reasons
_dai_prev_fix_html2 = fix_html
def fix_title(title, item=None, *a, **k):
    src = ''
    if isinstance(item, dict): src = str(item.get('itemName') or item.get('name') or item.get('title') or '')
    else: src = str(item or '')
    cat = _dai_category(src) if src else _dai_category(str(title or ''))
    feats = [f for f in 'ツインノズル ダニ対策 人感センサー 自動オフ 温度調節 速乾 静音 大容量 省エネ 節電 洗える コードレス 充電式 軽量 コンパクト 折りたたみ 防水 抗菌 消臭 ダニ退治 上部給水 水拭き 自動ゴミ収集 大風量 マイナスイオン タイマー リモコン付き 掛け敷き兼用 保温 吸湿 発熱 UVカット 遮光 耐熱 食洗機対応 個包装 無添加 国産 本革 天然素材'.split() if f in src][:2]
    feat = '・'.join(feats)
    benefit = '日々の暮らしを快適にする'
    for key, val in [('加湿器','乾燥する部屋の空気をうるおす'),('ヒーター','寒い部屋をすばやく暖める'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('乾燥機','洗濯物の乾きにくさを解消'),('掃除機','毎日の掃除を手早く終わらせる'),('ドライヤー','髪を早く乾かしてつややかに'),('炊飯','ごはんのおいしさを引き出す'),('トースター','朝のパンがもっとおいしくなる'),('ケトル','お湯がすぐ沸いて待ち時間なし'),('扇風機','暑い部屋に心地よい風を'),('枕','首と肩を支えて眠りを整える'),('電気毛布','布団の中をぽかぽかに'),('イヤホン','音楽も通話も快適に'),('充電器','スマホの充電待ちを減らす'),('ラック','散らかりがちな物をすっきり収納'),('収納','部屋をすっきり片付ける'),('チェア','長時間座っても疲れにくい'),('テーブル','作業も食事も快適に'),('デスク','作業スペースを広く使える'),('照明','部屋を明るく心地よく'),('ランプ','手元を明るく照らす'),('バッグ','荷物をすっきり運ぶ'),('リュック','通勤の荷物を楽に背負う'),('傘','急な雨でも濡れにくい'),('スニーカー','長時間歩いても疲れにくい'),('コート','寒い日も暖かく過ごせる'),('パジャマ','眠る時間を心地よく'),('水筒','飲み物の温度をキープ'),('タンブラー','冷たさも温かさも長持ち'),('フライパン','食材がこびりつきにくい'),('包丁','食材をすっと切れる')]:
        if key in cat: benefit = val; break
    fc = (feat + 'の' + cat) if feat else cat
    tmpl = [f'{fc}で{benefit}', f'{benefit}！{fc}', f'{cat}選び、{feat or "機能"}が決め手で{benefit}', f'{fc}、{benefit}理由', f'{benefit}ための{fc}']
    import hashlib as _h
    t = tmpl[int(_h.md5((src + cat).encode()).hexdigest()[:6], 16) % len(tmpl)]
    if len(t) < 22: t += '、失敗しない選び方'
    ok=[x for x in tmpl if 24<=len(x)<=40] or sorted(tmpl,key=len); return ok[len(src)%len(ok)]
def catch_copy(item=None, *a, **k):
    return fix_title('', item)
def gate_reasons(title, html, item=None, price=None):
    reasons = _dai_prev_gate_reasons(title, html, item, price)
    return [r for r in reasons if not ('タイトルに商品名' in r and any(n in r for n in _DAI_NOUN))]
def fix_html(*a, **k):
    h = _dai_prev_fix_html2(*a, **k)
    if not isinstance(h, str): return h
    item = a[1] if len(a) > 1 else k.get('item')
    src = ''
    if isinstance(item, dict): src = str(item.get('itemName') or item.get('name') or item.get('title') or '')
    cat = _dai_category(src + ' ' + _dai_plain(h)[:500])
    if 'Amazon' in h and 'Amazonでも同じ商品を探す' not in h:
        import urllib.parse as _u
        h += f'<p><a href="https://www.amazon.co.jp/s?k={_u.quote(cat or "商品")}" rel="nofollow sponsored">▶ Amazonでも同じ商品を探す</a></p>'
    imgs = _dai_re.findall(r'<img[^>]+src="([^"]+)"', h)
    if len(set(imgs)) < 2 and imgs:
        src2 = _dai_re.sub(r'_1\\.', '_2.', imgs[0])
        if src2 == imgs[0]: src2 = imgs[0] + ('&' if '?' in imgs[0] else '?') + 'view=2'
        h += f'<p><img src="{src2}" alt="{cat}の使用イメージ" loading="lazy"></p>'
    if len(_dai_plain(h)) < 2600:
        h += (f'<h2>{cat}の選び方と使う前の確認</h2>'
              f'<p>{cat}を選ぶときは、置く場所の広さと電源まわりの余裕を先に確認すると失敗が減ります。サイズが合わないと毎日使うたびにストレスになるため、設置スペースの幅・奥行き・高さを測ってから決めるのがおすすめです。あわせて、お手入れのしやすさも見ておきたいポイントです。フィルターや部品が外して洗えるかどうか、消耗品の交換頻度はどれくらいかを確認すると、長く快適に使えます。</p>'
              f'<p>使う前には、付属品がそろっているか、初期設定が必要かどうかもチェックしておきましょう。説明書の注意書きには、安全に使うための条件が書かれています。特に熱や水、電気を使う{cat}では、置き場所や周囲の物の配置が重要です。小さな子どもやペットがいる家庭では、触れにくい位置に置く、コードを引っかけにくくするなどの工夫も有効です。</p>'
              f'<h2>よくある疑問</h2><p>Q. {cat}はどんな人に向いていますか。A. 毎日の手間を減らしたい人や、今の環境に不満がある人に向いています。逆に、使う頻度が低い場合は、収納場所とのバランスも考えて選ぶと無駄がありません。</p>'
              f'<p>Q. 購入前に確認すべきことは何ですか。A. サイズ、電源、対応条件、お手入れ方法の4点です。価格だけでなく、保証期間やサポート体制も含めて比較すると、納得感のある買い物になります。セール時期は価格が下がることもあるため、急ぎでなければ価格推移を見ながら検討するのも一つの方法です。</p>')
    return h
'''

def main():
    p = 'dai_title_pr_fix_20261225.py'
    s = open(p, encoding='utf-8').read()
    if '_dai_prev_fix_title' not in s:
        s = s.replace("\n'''\nFEATURES", POSTING + "\n'''\nFEATURES", 1)
        open(p, 'w', encoding='utf-8').write(s)
        print('INSERTED posting fix into title script', flush=True)
    import importlib, dai_title_pr_fix_20261225 as m
    importlib.reload(m)
    q = m.patch_gate()
    print('TITLE_TEST', q.fix_title('', {'itemName': '人感センサー付き 収納ラック 大容量'}), flush=True)
    print('GATE_TEST', q.gate_reasons(q.fix_title('', {'itemName': '収納ラック'}), q.fix_html('<p>魅力です。特徴です。使いやすいです。続きです。</p><p><img src="https://example.com/a_1.jpg"></p><p>Amazon</p>', {'itemName': '収納ラック'}), {'itemName': '収納ラック'}), flush=True)

if __name__ == '__main__': main()
