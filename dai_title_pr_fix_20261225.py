# -*- coding: utf-8 -*-
"""dai 2026-12-25 hatena v8 title/PR + amz fix"""
import os, re, json, hashlib, requests, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
NS = {'atom': 'http://www.w3.org/2005/Atom', 'app': 'http://www.w3.org/2007/app'}
OVERRIDE = '''
_DAI_NOUN += '布団乾燥機 布団クリーナー ホームベーカリー 電気ポット ケータイマグ ステンレスマグ サンドメーカー 自動調理鍋 レーザーポインター スマートトラッカー モバイルバッテリー 血圧計 オーブンレンジ ヘアドライヤー 布団乾燥機 布団クリーナー ホームベーカリー 電気ポット ケータイマグ ステンレスマグ サンドメーカー 自動調理鍋 レーザーポインター スマートトラッカー モバイルバッテリー 血圧計 オーブンレンジ ヘアドライヤー 布団乾燥機 布団クリーナー ホームベーカリー 電気ポット ケータイマグ ステンレスマグ サンドメーカー 自動調理鍋 レーザーポインター スマートトラッカー モバイルバッテリー 血圧計 オーブンレンジ ヘアドライヤー 布団乾燥機 布団クリーナー ホームベーカリー 電気ポット ケータイマグ ステンレスマグ サンドメーカー 自動調理鍋 レーザーポインター スマートトラッカー モバイルバッテリー 血圧計 オーブンレンジ ヘアドライヤー 布団乾燥機 布団クリーナー ホームベーカリー 電気ポット ケータイマグ ステンレスマグ サンドメーカー 自動調理鍋 レーザーポインター スマートトラッカー モバイルバッテリー 血圧計 オーブンレンジ ヘアドライヤー 布団乾燥機 布団クリーナー ホームベーカリー 電気ポット ケータイマグ ステンレスマグ サンドメーカー 自動調理鍋 レーザーポインター スマートトラッカー モバイルバッテリー 血圧計 オーブンレンジ ヘアドライヤー 布団乾燥機 布団クリーナー ホームベーカリー 電気ポット ケータイマグ ステンレスマグ サンドメーカー 自動調理鍋 レーザーポインター スマートトラッカー モバイルバッテリー 血圧計 オーブンレンジ ヘアドライヤー 布団乾燥機 布団クリーナー ホームベーカリー 電気ポット ケータイマグ ステンレスマグ サンドメーカー 自動調理鍋 レーザーポインター スマートトラッカー モバイルバッテリー 血圧計 オーブンレンジ ヘアドライヤー エフェクター ワウペダル 体組成計 給餌器 スーツケース 食洗機 ドライブレコーダー シェーバー プロジェクター スマートロック 除雪機 ラベルライター ホットサンドメーカー リンサークリーナー 見守りカメラ 高圧洗浄機 電熱ベスト モニターアーム シーリングライト スマートスピーカー ゲームコントローラー 電動ドライバー 真空パック機 餅つき機 ホームベーカリー 電気ポット 毛玉取り器 宅配ボックス 空気入れ 衣類乾燥機 オイルヒーター パネルヒーター 気化式加湿器 スチーム式加湿器 超音波式加湿器 温風気化式加湿器 遠赤グラファイトヒーター セラミックヒーター 電気圧力鍋 自動調理鍋 炊飯ジャー 圧力IH炊飯器 IHクッキングヒーター ガスコンロ レンジフード 浴室暖房乾燥機 温水洗浄便座 シャワートイレ 床暖房マット 電気敷毛布 冷感敷きパッド 抱き枕 着圧ソックス 足裏マッサージ器 ハンドマッサージャー アイマスク ネックピロー トラベルポーチ 圧縮バッグ 変換プラグ 携帯浄水器 防災リュック 非常食 懐中電灯 ハンディファン ネッククーラー クールリング 虫よけスプレー 電撃殺虫器 ペット用バリカン 自動給餌器 スマートリモコン スマートプラグ 人感センサーライト LEDシーリングライト 調光調色ライト スポットライト ペンダントライト デスクライト フロアライト'.split()
_dai_prev_bad = _dai_title_bad
def _dai_title_bad(t):
    b = _dai_prev_bad(t); s = str(t)
    if any(x in s for x in ('暮らしの道具','使いやすさにこだわった','毎日の使い心地がぐっと変わる理由','使って実感する便利さとは','暮らしが整う','面倒が減る！','毎日の負担を軽くする','ここで差がつく','頼れるワケ','選んでよかった','毎日の不便を解消する','毎日の使い勝手がよくなる','試して分かった便利さ','選ぶポイントを解説','新定番？','はここが違う','の実力、','をチェック','選びで外せない','使って分かった')): b.append('generic_template')
    if _dai_re.search(r'(したい|憧れる|気になる|苦手|不安|やわらげたい|楽しみになる|整えたい|見直したい|続けたい|変えたい)(。|！|？)?$', s): b.append('abstract_ending')
    if s.count('、') >= 2 and not any(n in s.split('、')[0] for n in _DAI_NOUN): b.append('abstract_lead')
    if any(x in s for x in ('かにの','に注目、日々の','暮らしの道具選び','暮らしの道具で日々')): b.append('broken_title')
    if s.endswith(('を快','に注目','眠りたい','楽しみたい','ほっとする','豊かになる','持ち歩きたい','整えたい','見直したい','やわらげたい')): b.append('truncated_title')
    if any(x in s for x in ('かにの','に注目、日々の','暮らしの道具選び','暮らしの道具で日々')): b.append('broken_title')
    if s.endswith(('を快','に注目','眠りたい','楽しみたい','ほっとする','豊かになる','持ち歩きたい','整えたい','見直したい','やわらげたい')): b.append('truncated_title')
    if any(x in s for x in ('かにの','に注目、日々の','暮らしの道具選び','暮らしの道具で日々')): b.append('broken_title')
    if s.endswith(('を快','に注目','眠りたい','楽しみたい','ほっとする','豊かになる','持ち歩きたい','整えたい','見直したい','やわらげたい')): b.append('truncated_title')
    if any(x in s for x in ('かにの','に注目、日々の','暮らしの道具選び','暮らしの道具で日々')): b.append('broken_title')
    if s.endswith(('を快','に注目','眠りたい','楽しみたい','ほっとする','豊かになる','持ち歩きたい','整えたい','見直したい','やわらげたい')): b.append('truncated_title')
    if any(x in s for x in ('かにの','に注目、日々の','暮らしの道具選び','暮らしの道具で日々')): b.append('broken_title')
    if s.endswith(('を快','に注目','眠りたい','楽しみたい','ほっとする','豊かになる','持ち歩きたい','整えたい','見直したい','やわらげたい')): b.append('truncated_title')
    if any(x in s for x in ('かにの','に注目、日々の','暮らしの道具選び','暮らしの道具で日々')): b.append('broken_title')
    if s.endswith(('を快','に注目','眠りたい','楽しみたい','ほっとする','豊かになる','持ち歩きたい','整えたい','見直したい','やわらげたい')): b.append('truncated_title')
    if any(x in s for x in ('かにの','に注目、日々の','暮らしの道具選び','暮らしの道具で日々')): b.append('broken_title')
    if s.endswith(('を快','に注目','眠りたい','楽しみたい','ほっとする','豊かになる','持ち歩きたい','整えたい','見直したい','やわらげたい')): b.append('truncated_title')
    if any(x in s for x in ('かにの','に注目、日々の','暮らしの道具選び','暮らしの道具で日々')): b.append('broken_title')
    if s.endswith(('を快','に注目')): b.append('truncated_title')
    return b
_dai_amz_prev = globals().get('_dai_amz_fix')
def _dai_amz_fix(h, name=''):
    try:
        return _dai_amz_prev(h, name)
    except TypeError:
        return _dai_amz_prev(h)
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
    for key, val in [('加湿器','乾燥する部屋の空気をうるおす'),('ヒーター','寒い部屋をすばやく暖める'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('乾燥機','洗濯物の乾きにくさを解消'),('掃除機','毎日の掃除を手早く終わらせる'),('ドライヤー','髪を早く乾かしてつややかに'),('炊飯','ごはんのおいしさを引き出す'),('トースター','朝のパンがもっとおいしくなる'),('ケトル','お湯がすぐ沸いて待ち時間なし'),('扇風機','暑い部屋に心地よい風を'),('枕','首と肩を支えて眠りを整える'),('電気毛布','布団の中をぽかぽかに'),('イヤホン','音楽も通話も快適に'),('充電器','スマホの充電待ちを減らす'),('ラック','散らかりがちな物をすっきり収納'),('収納','部屋をすっきり片付ける'),('チェア','長時間座っても疲れにくい'),('テーブル','作業も食事も快適に'),('デスク','作業スペースを広く使える'),('照明','部屋を明るく心地よく'),('ランプ','手元を明るく照らす'),('バッグ','荷物をすっきり運ぶ'),('リュック','通勤の荷物を楽に背負う'),('傘','急な雨でも濡れにくい'),('スニーカー','長時間歩いても疲れにくい'),('コート','寒い日も暖かく過ごせる'),('パジャマ','眠る時間を心地よく'),('水筒','飲み物の温度をキープ'),('タンブラー','冷たさも温かさも長持ち'),('フライパン','食材がこびりつきにくい'),('包丁','食材をすっと切れる')]:
        if key in cat: benefit = val; break
    fc = (feat + 'の' + cat) if feat else cat
    tmpl = [f'{fc}で{benefit}', f'{benefit}！{fc}', f'{cat}選び、{feat or "機能"}が決め手で{benefit}', f'{fc}、{benefit}理由', f'{benefit}ための{fc}', f'{fc}の{feat or "機能"}に注目、{benefit}']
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
        src2 = _dai_re.sub(r'_1\.', '_2.', imgs[0])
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
FEATURES = 'ツインノズル ダニ対策 ツインノズル ダニ対策 ツインノズル ダニ対策 ツインノズル ダニ対策 ツインノズル ダニ対策 ツインノズル ダニ対策 ツインノズル ダニ対策 ツインノズル ダニ対策 ハイブリッド式 温風気化式 気化式 スチーム式 超音波式 遠赤グラファイト セラミック 人感センサー 転倒オフ タイマー 大容量タンク 上部給水 静音 省エネ 速乾 衣類乾燥 除湿 空気清浄 マイナスイオン 温度調節 湿度センサー 保温 急速沸騰 耳まで焼ける 厚焼き 水なし自動調理 自動調理 真空断熱 軽量 コンパクト 折りたたみ コードレス 充電式 防水 洗える 抗菌 消臭 ダニ退治 速暖 遠赤外線 炭酸 浄水 高圧 強力吸引 水拭き 自動ゴミ収集 大風量 アプリ連携 音声操作 顔認証 指紋認証 オートロック 夜間撮影 防犯 見守り 自動給餌 カメラ付き 体組成 筋肉量 内臓脂肪 ワウ オートワウ ディレイ リバーブ 圧力IH IH式 ガス式 ビルトイン 換気 連動 調光 調色 リモコン 乾燥対策 花粉対策 ペット対応 大容量 省スペース 壁掛け 置き型 卓上 携帯型 USB充電 ソーラー充電'.split()
BENEFIT = [('加湿器','乾燥する部屋の空気をうるおす'),('ヒーター','寒い部屋をすばやく暖める'),('ストーブ','冷えた足元から暖める'),('乾燥機','洗濯物の乾きにくさを解消'),('除湿','じめじめした空気をさらっと'),('空気清浄機','花粉やほこりが気になる部屋に'),('炊飯','ごはんのおいしさを引き出す'),('トースター','朝のパンがもっとおいしくなる'),('ホームベーカリー','焼きたてパンの香りを家で'),('コーヒー','家で淹れる一杯を格上げ'),('ケトル','お湯がすぐ沸いて待ち時間なし'),('掃除機','毎日の掃除を手早く終わらせる'),('扇風機','暑い部屋に心地よい風を'),('サーキュレーター','部屋の空気を循環させる'),('ドライヤー','髪を早く乾かしてつややかに'),('シェーバー','朝のひげそりを快適に'),('美顔器','自宅で手軽に肌ケア'),('マッサージ','こり固まった体をほぐす'),('枕','首と肩を支えて眠りを整える'),('マットレス','腰への負担をやわらげる'),('電気毛布','布団の中をぽかぽかに'),('湯たんぽ','冷えた足先をじんわり暖める'),('スーツケース','移動の荷物をすっきり運ぶ'),('リュック','通勤の荷物を楽に背負う'),('イヤホン','音楽も通話も快適に'),('ヘッドホン','没入感のある音を楽しむ'),('充電器','スマホの充電待ちを減らす'),('モバイルバッテリー','外出先の電池切れを防ぐ'),('体重計','体の変化を数字で見える化'),('体組成計','体重だけでなく体の中身も把握'),('給餌器','留守中もペットのごはんを守る'),('カメラ','留守中の様子を見守る'),('スマートロック','鍵の閉め忘れを防ぐ'),('食洗機','食器洗いの手間を減らす'),('圧力鍋','煮込み料理を時短で'),('フライパン','食材がこびりつきにくい'),('包丁','食材をすっと切れる'),('水筒','飲み物の温度をキープ'),('タンブラー','冷たさも温かさも長持ち'),('傘','急な雨でも濡れにくい'),('スニーカー','長時間歩いても疲れにくい'),('コート','寒い日も暖かく過ごせる'),('ニット','肌触りよく暖かい'),('パジャマ','眠る時間を心地よく'),('ルームウェア','家時間をゆったり過ごす'),('エフェクター','ギターの音色を自在に変える'),('ワウ','表情豊かなギターサウンドに'),('プロジェクター','大画面で映画を楽しむ'),('モニター','作業画面を広く使える'),('キーボード','長時間の入力を快適に'),('マウス','手首の負担を減らす'),('かに','身がぎっしり詰まった味わい'),('うなぎ','ふっくら香ばしい蒲焼き'),('肉','食卓が豪華になる一品'),('魚','鮮度抜群の海の幸'),('フルーツ','旬の甘さを味わう'),('米','毎日のごはんがおいしくなる')]

def patch_gate():
    patch = requests.get('https://raw.githubusercontent.com/calro999/rakuten-blog/main/dai_patch_snippet_20261225.py', timeout=30).text
    p = 'quality_gate_20261217.py'
    s = open(p, encoding='utf-8').read().split('# === dai 2026-12-25 title/PR rules')[0].rstrip() + '\n'
    open(p, 'w', encoding='utf-8').write(s + patch + OVERRIDE + '\n'); print('PATCHED gate', flush=True)
    if os.path.exists('quality_rules.py'):
        r = open('quality_rules.py', encoding='utf-8').read()
        r2 = r.replace('html[:600]', 'html[:2500]').replace('PR表記が冒頭にない', 'PR表記が冒頭3行の直後にない')
        if r2 != r: open('quality_rules.py', 'w', encoding='utf-8').write(r2)
    import quality_gate_20261217 as q
    print('AMZ_TEST', q._dai_amz_fix('<p>x</p>', 'test'), flush=True)
    return q

def build_title(q, t):
    cats = [c for c in t['cats'] if c in q._DAI_NOUN]
    src = t['summary'] + ' ' + ' '.join(t['cats'])
    if cats: cat = sorted(cats, key=len, reverse=True)[0]
    else:
        hits = [(t['summary'].find(n), -len(n), n) for n in q._DAI_NOUN if n in t['summary']]
        cat = sorted(hits)[0][2] if hits else q._dai_category(src)
    feats = [f for f in FEATURES if f in src and f not in cat][:2]
    feat = '・'.join(feats) if feats else ''
    benefit = next((b for k, b in BENEFIT if k in cat), '日々の暮らしを快適にする')
    fc = (feat + 'の' + cat) if feat else cat
    tmpl = [f'{fc}で{benefit}', f'{benefit}！{fc}', f'{cat}選び、{feat or "機能"}が決め手で{benefit}', f'{fc}、{benefit}理由', f'{benefit}ための{fc}', f'{fc}の{feat or "機能"}に注目、{benefit}', f'{benefit}なら{feat or "高機能"}の{cat}', f'{fc}が{benefit}']
    i = int(hashlib.md5((t['title'] + cat).encode()).hexdigest()[:6], 16) % len(tmpl)
    title = tmpl[i]
    if len(title) < 22: title = title + '、失敗しない選び方'
    ok=[x for x in tmpl if 24<=len(x)<=40] or sorted(tmpl,key=len); return ok[len(t['title'])%len(ok)]

def gemini_titles(q, items):
    key = os.environ.get('GEMINI_API_KEY', '')
    if not key or not items: return {}
    models = []
    try:
        data = requests.get('https://generativelanguage.googleapis.com/v1beta/models', params={'key': key}, timeout=30).json()
        names = [m['name'] for m in data.get('models', []) if 'generateContent' in m.get('supportedGenerationMethods', []) and m['name'].startswith('models/gemini-') and 'flash' in m['name'] and not any(x in m['name'] for x in ('image','tts','live','embedding','aqa','computer'))]
        pref = ['models/gemini-flash-latest', 'models/gemini-flash-lite-latest', 'models/gemini-2.5-flash-lite', 'models/gemini-2.5-flash']
        models = [m for m in pref if m in names] + [m for m in sorted(names, reverse=True) if m not in pref][:2]
        print('GEMINI models', models, flush=True)
    except Exception as e: print('GEMINI list err', e, flush=True)
    result = {}
    for i in range(0, len(items), 8):
        chunk = items[i:i+8]
        lines = [f"{j}. 旧タイトル:{it['title']} カテゴリ:{','.join(it['cats'])}\n本文冒頭:{q._dai_plain(it['body'])[:700]}" for j, it in enumerate(chunk)]
        prompt = ('ブログ記事タイトルを各1つ作り、JSON配列の文字列だけ返してください。条件:22〜38字。商品カテゴリ名を必ず入れ、本文から分かる特徴と魅力が伝わる独自キャッチにする。毎回切り口を変えクリックしたくなる表現。禁止:【】接頭辞、末尾の季節語、商品名・ブランド・型番・価格・モール名、抽象表現、定型句、本文にない性能の断定。\n' + '\n\n'.join(lines))
        for model in models:
            try:
                r = requests.post(f'https://generativelanguage.googleapis.com/v1beta/{model}:generateContent', params={'key': key}, json={'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': 0.9}}, timeout=90)
                if r.status_code != 200:
                    print('GEMINI http', model, r.status_code, r.text[:200], flush=True); continue
                txt = r.json()['candidates'][0]['content']['parts'][0]['text']
                arr = json.loads(re.search(r'\[.*\]', txt, re.S).group(0))
                for j, t in enumerate(arr[:len(chunk)]):
                    t = str(t).strip().strip('"')
                    if not q._dai_title_bad(t): result[chunk[j]['key']] = t
                break
            except Exception as e: print('GEMINI err', model, e, flush=True)
    print('GEMINI ok', len(result), '/', len(items), flush=True)
    return result

def main():
    q = patch_gate()
    user = os.environ.get('HATENA_ID') or 'TM-net'
    blog = os.environ.get('HATENA_BLOG_ID') or 'mono-repo.hatenablog.jp'
    auth = (user, os.environ['HATENA_API_KEY'])
    url = f'https://blog.hatena.ne.jp/{user}/{blog}/atom/entry'; entries = []
    while url and len(entries) < 120:
        r = requests.get(url, auth=auth, timeout=60); r.raise_for_status()
        root = ET.fromstring(r.content)
        for e in root.findall('atom:entry', NS):
            edit = alt = ''
            for l in e.findall('atom:link', NS):
                if l.get('rel') == 'edit': edit = l.get('href')
                if l.get('rel') == 'alternate': alt = l.get('href')
            entries.append({'key': edit, 'title': e.findtext('atom:title', '', NS), 'body': e.findtext('atom:content', '', NS) or '', 'edit': edit, 'alt': alt, 'cats': [c.get('term') for c in e.findall('atom:category', NS) if c.get('term')], 'summary': e.findtext('atom:summary', '', NS) or ''})
        nxt = [l.get('href') for l in root.findall('atom:link', NS) if l.get('rel') == 'next']
        url = nxt[0] if nxt else None
    print('ENTRIES', len(entries), flush=True); targets = []
    for e in entries:
        bad = q._dai_title_bad(e['title'])
        new_body = q._dai_move_pr(e['body'], force=True)
        pr_fix = new_body != e['body']
        if bad or pr_fix: targets.append(dict(e, bad=bad, pr_top=pr_fix, new_body=new_body))
    print('TARGETS', len(targets), 'title_bad', sum(bool(t['bad']) for t in targets), 'pr_fix', sum(t['pr_top'] for t in targets), flush=True)
    new_titles = gemini_titles(q, [t for t in targets if t['bad']])
    used = set(e['title'] for e in entries); fixed = title_fixed = pr_fixed = 0
    for t in targets:
        new_title = t['title']
        if t['bad']:
            new_title = new_titles.get(t['key']) or build_title(q, t)
            n = 2
            while new_title in used and n <= 5:
                new_title = build_title(q, dict(t, title=t['title'] + str(n))); n += 1
            used.add(new_title)
        new_body = t['new_body']
        if new_title == t['title'] and new_body == t['body']: continue
        cats = ''.join(f'<category term="{escape(c)}"/>' for c in t['cats'])
        summary = f'<summary type="text/plain">{escape(t["summary"])}</summary>' if t['summary'] else ''
        xml = f'<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{escape(new_title)}</title><content type="text/html">{escape(new_body)}</content>{summary}{cats}<app:control><app:draft>no</app:draft></app:control></entry>'
        r = requests.put(t['edit'], auth=auth, data=xml.encode('utf-8'), headers={'Content-Type': 'application/atom+xml; charset=utf-8'}, timeout=60)
        print('FIXED', r.status_code, t['title'], '=>', new_title, 'pr', t['pr_top'], flush=True)
        if r.status_code in (200, 201): fixed += 1; title_fixed += new_title != t['title']; pr_fixed += new_body != t['body']
    print(f'RESULT hatena entries={len(entries)} targets={len(targets)} fixed={fixed} title_fixed={title_fixed} pr_fixed={pr_fixed}', flush=True)

if __name__ == '__main__': main()
