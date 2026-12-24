import pathlib, re
V9 = r'''
# dai title fix v9 20261225: category/feature only from product name, no truncation
_dai_prev_bad9 = globals().get('_dai_title_bad')
def _dai_title_bad(t):
    t = str(t or '')
    if _dai_prev_bad9 and _dai_prev_bad9(t): return True
    if re.search(r'の[^の]{1,5}の', t) and 'に注目' in t: return True
    if t.endswith(('を快','暮らしを快','に注目')): return True
    if '日々の暮らしを快' in t or 'かにの' in t: return True
    return False
_DAI_NOUN9 = '布団乾燥機 布団クリーナー ロボット掃除機 コードレス掃除機 掃除機 加湿器 除湿機 空気清浄機 サーキュレーター 扇風機 ヒーター こたつ 電気毛布 着る毛布 ブランケット 掛け布団 敷き布団 枕 マットレス トースター 電気ケトル 炊飯器 電子レンジ オーブンレンジ ホットプレート たこ焼き器 コーヒーメーカー ヨーグルトメーカー スロークッカー 電気圧力鍋 圧力鍋 フライパン 鍋 包丁 まな板 水筒 マグカップ タンブラー ラック 収納ボックス 収納ケース チェスト ワゴン サイドテーブル テーブル チェア ソファ ベッド デスク モニター キーボード マウス イヤホン ヘッドホン スピーカー 充電器 モバイルバッテリー ライト ランプ 照明 ドライヤー シェーバー 電動歯ブラシ 美顔器 マッサージガン バッグ リュック 財布 傘 レインコート スニーカー サンダル ジャケット コート パジャマ ルームウェア タオル バスタオル シャンプー 化粧水 美容液 日焼け止め 入浴剤 かに えび ほたて いくら うなぎ 牛肉 豚肉 鶏肉 米 お茶 コーヒー チョコレート クッキー ケーキ アイス ジュース ワイン ビール'.split()
_DAI_FEAT9 = 'ツインノズル ダニ対策 人感センサー 温度調節 静音 大容量 小型 軽量 コンパクト 省スペース 折りたたみ 防水 防臭 抗菌 消臭 除菌 UVカット 速乾 吸水 保温 保冷 真空断熱 コードレス 充電式 USB充電 自動 遠赤外線 ハイブリッド 超音波 スチーム タイマー リモコン 洗える 丸洗い ノンフライ 減塩 糖質オフ 高たんぱく 国産 無添加 オーガニック 冷凍 個包装 ギフト'.split()
_DAI_BEN9 = {'布団乾燥機':'布団の湿気とダニをまとめてケアできる','布団クリーナー':'布団のほこりとダニを吸い取って清潔に眠れる','掃除機':'床のほこりを手早く吸い取って掃除がラクになる','加湿器':'乾燥した部屋の空気をうるおして喉を守れる','除湿機':'部屋の湿気を取り除いてカビと結露を防げる','空気清浄機':'花粉とほこりを除去して空気をきれいに保てる','ヒーター':'足元から素早く暖まって寒い部屋でも快適に過ごせる','電気毛布':'布団の中をぽかぽかに温めて冷えを防げる','トースター':'パンを外はカリッと中はふんわり焼き上げられる','電気ケトル':'必要な分だけ素早く沸かして朝の支度がはかどる','炊飯器':'ご飯をふっくら炊き上げて毎日の食卓が楽しみになる','ホットプレート':'家族で囲んで焼きたてを楽しめる','コーヒーメーカー':'自宅で香り高いコーヒーを手軽に淹れられる','ヨーグルトメーカー':'自宅で手作りヨーグルトを気軽に楽しめる','スロークッカー':'材料を入れてほったらかしで煮込みが完成する','電気圧力鍋':'煮込み料理を短時間でトロトロに仕上げられる','水筒':'飲み物の温度を保って外出先でもおいしく飲める','マグカップ':'温かい飲み物をゆったり楽しめる','ラック':'散らかった物をすっきり収納して部屋が片付く','収納ボックス':'物を分けて収納できて探し物の時間が減る','サイドテーブル':'ソファ横に置いて飲み物や本を手元に置ける','テーブル':'食事も作業もゆったりできる場所が作れる','チェア':'長時間座っても疲れにくく姿勢が安定する','ソファ':'くつろぎの時間がもっと心地よくなる','モニター':'画面が広くなって作業効率が上がる','イヤホン':'周りの音を気にせず音楽に集中できる','充電器':'外出先でも電池切れの心配が減る','ドライヤー':'髪を素早く乾かして朝の支度が短くなる','バッグ':'荷物を整理して持ち運びがラクになる','リュック':'両手が空いて移動がぐっとラクになる','タオル':'水をしっかり吸って肌触りも気持ちいい','シャンプー':'髪と頭皮をすっきり洗って指通りが良くなる','入浴剤':'お風呂の時間がほっとするご褒美になる'}
def _dai_category9(src):
    hits = [n for n in _DAI_NOUN9 if n in src]
    if hits: return max(hits, key=len)
    try: return _dai_category(src)
    except Exception: return '暮らしの道具'
def fix_title(title='', item=None, *a, **k):
    src = ''
    if isinstance(item, dict):
        src = str(item.get('itemName') or item.get('name') or item.get('title') or '')
    elif isinstance(item, str): src = item
    if not src: src = str(title or '')
    cat = _dai_category9(src)
    feats = [f for f in _DAI_FEAT9 if f in src and f not in cat][:2]
    feat = '・'.join(feats) if feats else '使いやすさ'
    ben = _DAI_BEN9.get(cat) or next((v for kk, v in _DAI_BEN9.items() if kk in cat), '毎日の手間を減らして快適に使える')
    forms = [f'{cat}は{feat}で{ben}', f'{feat}の{cat}で{ben}', f'{ben}！{feat}の{cat}', f'{cat}選びは{feat}が決め手、{ben}', f'{feat}で差がつく{cat}、{ben}']
    ok = [x for x in forms if 24 <= len(x) <= 40] or sorted(forms, key=len)
    return ok[sum(map(ord, src)) % len(ok)]
def catch_copy(title='', item=None, *a, **k):
    return fix_title(title, item, *a, **k)
'''
gate = pathlib.Path('quality_gate_20261217.py')
s = gate.read_text(encoding='utf-8')
if 'dai title fix v9' not in s:
    gate.write_text(s + V9, encoding='utf-8'); print('gate v9 appended')
else: print('gate v9 already')
p = pathlib.Path('dai_title_pr_fix_20261225.py')
t = p.read_text(encoding='utf-8')
reps = [
 ("src = t['summary'] + ' ' + re.sub(r'<[^>]+>', ' ', t['body'])[:1200]", "src = t['summary']"),
 ("cat = q._dai_category(src + ' ' + t['title'])", "cat = q._dai_category9(src) if hasattr(q,'_dai_category9') else q._dai_category(src)"),
 ("t = forms[h % len(forms)]; return t[:38] if len(t) > 38 else t", "ok=[x for x in forms if 24<=len(x)<=40] or sorted(forms,key=len); return ok[h%len(ok)]"),
]
for a, b in reps:
    if a in t: t = t.replace(a, b); print('patched', a[:40])
    elif b in t: print('already', b[:40])
    else: print('NOT FOUND', a[:60])
if "'布団乾燥機': '布団の湿気" not in t:
    t = t.replace("'乾燥機': '洗濯物の乾きにくさを解消して部屋干しを快適にする',", "'布団乾燥機': '布団の湿気とダニをまとめてケアできる', '布団クリーナー': '布団のほこりとダニを吸い取って清潔に眠れる', '乾燥機': '洗濯物の乾きにくさを解消して部屋干しを快適にする',", 1)
    print('benefit added')
p.write_text(t, encoding='utf-8')
print('fix3 done')
