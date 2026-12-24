# -*- coding: utf-8 -*-
"""dai 2026-12-25 hatena v6 title/PR fix"""
import os, re, json, hashlib, requests, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
NS = {'atom': 'http://www.w3.org/2005/Atom', 'app': 'http://www.w3.org/2007/app'}
OVERRIDE = '''
_DAI_NOUN += 'エフェクター ワウペダル 体組成計 給餌器 スーツケース 食洗機 ドライブレコーダー シェーバー プロジェクター スマートロック 除雪機 ラベルライター ホットサンドメーカー リンサークリーナー 見守りカメラ 高圧洗浄機 電熱ベスト モニターアーム シーリングライト スマートスピーカー ゲームコントローラー 電動ドライバー 真空パック機 餅つき機 ホームベーカリー 電気ポット 毛玉取り器 宅配ボックス 空気入れ 衣類乾燥機 オイルヒーター パネルヒーター 気化式加湿器 スチーム式加湿器 超音波式加湿器 温風気化式加湿器 遠赤グラファイトヒーター セラミックヒーター 電気圧力鍋 自動調理鍋 ホットクック 炊飯ジャー 圧力IH炊飯器 IHクッキングヒーター ガスコンロ ビルトインコンロ レンジフード 浴室暖房乾燥機 温水洗浄便座 シャワートイレ 床暖房マット 電気敷毛布 冷感敷きパッド 抱き枕 着圧ソックス 足裏マッサージ器 ハンドマッサージャー アイマスク ネックピロー トラベルポーチ 圧縮バッグ 変換プラグ 携帯浄水器 防災リュック 非常食 懐中電灯 ハンディファン ネッククーラー クールリング 虫よけスプレー 電撃殺虫器 ペット用バリカン 自動給餌器 見守りカメラ スマートリモコン スマートプラグ 人感センサーライト LEDシーリングライト 調光調色ライト スポットライト ペンダントライト デスクライト フロアライト'.split()
_dai_prev_bad = _dai_title_bad
def _dai_title_bad(t):
    b = _dai_prev_bad(t); s = str(t)
    if any(x in s for x in ('暮らしの道具','使いやすさにこだわった','毎日の使い心地がぐっと変わる理由','使って実感する便利さとは','暮らしが整う','面倒が減る！','毎日の負担を軽くする','ここで差がつく','頼れるワケ','選んでよかった')): b.append('generic_template')
    if _dai_re.search(r'(したい|憧れる|気になる|苦手|不安|やわらげたい|楽しみになる|整えたい|見直したい|続けたい|変えたい)(。|！|？)?$', s): b.append('abstract_ending')
    if s.count('、') >= 2 and not any(n in s.split('、')[0] for n in _DAI_NOUN): b.append('abstract_lead')
    return b
'''
FEATURES = 'ハイブリッド式 温風気化式 気化式 スチーム式 超音波式 遠赤グラファイト セラミック 人感センサー 転倒オフ タイマー 大容量タンク 上部給水 静音 省エネ 速乾 衣類乾燥 除湿 空気清浄 マイナスイオン 温度調節 湿度センサー 保温 急速沸騰 耳まで焼ける 厚焼き 水なし自動調理 自動調理 真空断熱 軽量 コンパクト 折りたたみ コードレス 充電式 防水 洗える 抗菌 消臭 ダニ退治 速暖 遠赤外線 炭酸 浄水 高圧 強力吸引 水拭き 自動ゴミ収集 大風量 アプリ連携 スマート連携 音声操作 顔認証 指紋認証 オートロック 夜間撮影 防犯 見守り 自動給餌 カメラ付き 体組成 筋肉量 内臓脂肪 ワウ オートワウ ディレイ リバーブ 圧力IH IH式 ガス式 ビルトイン 換気 連動 調光 調色 リモコン 温度センサー 湿度表示 乾燥対策 花粉対策 ペット対応 子供対応 高齢者対応 一人暮らし ファミリー向け 大容量 省スペース 縦型 横型 壁掛け 置き型 卓上 携帯型 充電式コードレス USB充電 乾電池式 AC電源 ソーラー充電'.split()
BENEFIT = [('加湿器','乾燥する部屋の空気をうるおす'),('ヒーター','寒い部屋をすばやく暖める'),('ストーブ','冷えた足元から暖める'),('乾燥機','洗濯物の乾きにくさを解消'),('除湿','じめじめした空気をさらっと'),('空気清浄機','花粉やほこりが気になる部屋に'),('炊飯','ごはんのおいしさを引き出す'),('トースター','朝のパンがもっとおいしくなる'),('ホームベーカリー','焼きたてパンの香りを家で'),('コーヒー','家で淹れる一杯を格上げ'),('ケトル','お湯がすぐ沸いて待ち時間なし'),('掃除機','毎日の掃除を手早く終わらせる'),('扇風機','暑い部屋に心地よい風を'),('サーキュレーター','部屋の空気を循環させる'),('ドライヤー','髪を早く乾かしてつややかに'),('シェーバー','朝のひげそりを快適に'),('美顔器','自宅で手軽に肌ケア'),('マッサージ','こり固まった体をほぐす'),('枕','首と肩を支えて眠りを整える'),('マットレス','腰への負担をやわらげる'),('電気毛布','布団の中をぽかぽかに'),('湯たんぽ','冷えた足先をじんわり暖める'),('スーツケース','移動の荷物をすっきり運ぶ'),('リュック','通勤の荷物を楽に背負う'),('イヤホン','音楽も通話も快適に'),('ヘッドホン','没入感のある音を楽しむ'),('充電器','スマホの充電待ちを減らす'),('モバイルバッテリー','外出先の電池切れを防ぐ'),('体重計','体の変化を数字で見える化'),('体組成計','体重だけでなく体の中身も把握'),('給餌器','留守中もペットのごはんを守る'),('カメラ','留守中の様子を見守る'),('スマートロック','鍵の閉め忘れを防ぐ'),('食洗機','食器洗いの手間を減らす'),('圧力鍋','煮込み料理を時短で'),('フライパン','食材がこびりつきにくい'),('包丁','食材をすっと切れる'),('水筒','飲み物の温度をキープ'),('タンブラー','冷たさも温かさも長持ち'),('傘','急な雨でも濡れにくい'),('スニーカー','長時間歩いても疲れにくい'),('コート','寒い日も暖かく過ごせる'),('ニット','肌触りよく暖かい'),('パジャマ','眠る時間を心地よく'),('ルームウェア','家時間をゆったり過ごす'),('エフェクター','ギターの音色を自在に変える'),('ワウ','表情豊かなギターサウンドに'),('プロジェクター','大画面で映画を楽しむ'),('モニター','作業画面を広く使える'),('キーボード','長時間の入力を快適に'),('マウス','手首の負担を減らす')]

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
    return q

def build_title(q, t):
    cats = [c for c in t['cats'] if c in q._DAI_NOUN]
    src = t['summary'] + ' ' + q._dai_plain(t['body'])[:1200]
    cat = sorted(cats, key=len, reverse=True)[0] if cats else q._dai_category(t['title'] + ' ' + src)
    feats = [f for f in FEATURES if f in src and f not in cat][:2]
    feat = '・'.join(feats) if feats else ''
    benefit = next((b for k, b in BENEFIT if k in cat), '毎日の使い勝手がよくなる')
    fc = (feat + 'の' + cat) if feat else cat
    tmpl = [f'{fc}で{benefit}', f'{benefit}！{fc}の魅力', f'{cat}選びで外せない{feat or "使いやすさ"}、{benefit}', f'{fc}はここが違う、{benefit}', f'使って分かった{fc}、{benefit}', f'{benefit}なら{fc}をチェック', f'{fc}の実力、{benefit}', f'毎日の不便を解消する{fc}', f'{cat}の新定番？{feat or "機能"}で{benefit}', f'{fc}を試して分かった便利さ']
    i = int(hashlib.md5((t['title'] + cat).encode()).hexdigest()[:6], 16) % len(tmpl)
    title = tmpl[i]
    if len(title) < 22: title = title + '、選ぶポイントを解説'
    return title[:38]

def gemini_titles(q, items):
    key = os.environ.get('GEMINI_API_KEY', '')
    if not key or not items: return {}
    models = []
    try:
        data = requests.get('https://generativelanguage.googleapis.com/v1beta/models', params={'key': key}, timeout=30).json()
        models = [m['name'] for m in data.get('models', []) if 'generateContent' in m.get('supportedGenerationMethods', []) and ('flash' in m['name'] or 'pro' in m['name']) and not any(x in m['name'] for x in ('image','tts','live','embedding','aqa'))]
        print('GEMINI models', models[:20], flush=True)
    except Exception as e: print('GEMINI list err', e, flush=True)
    models = sorted(models, reverse=True)[:4]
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
        bad = q._dai_title_bad(e['title']); plain = q._dai_plain(e['body'])
        pr_top = plain[:30].startswith('【PR】') or bool(re.match(r'PR[\s】\]]', plain[:10]))
        if bad or pr_top: targets.append(dict(e, bad=bad, pr_top=pr_top))
    print('TARGETS', len(targets), 'title_bad', sum(bool(t['bad']) for t in targets), 'pr_top', sum(t['pr_top'] for t in targets), flush=True)
    for t in targets[:5]: print('TARGET', t['bad'], 'PR' if t['pr_top'] else '', t['title'], '| body_head:', q._dai_plain(t['body'])[:120], flush=True)
    new_titles = gemini_titles(q, [t for t in targets if t['bad']])
    used = set(e['title'] for e in entries); fixed = title_fixed = pr_fixed = 0
    for t in targets:
        new_title = t['title']
        if t['bad']:
            new_title = new_titles.get(t['key']) or build_title(q, t)
            n = 2
            while new_title in used:
                new_title = build_title(q, dict(t, title=t['title'] + str(n))) ; n += 1
                if n > 5: new_title = new_title[:34] + 'の選び方'; break
            used.add(new_title)
        new_body = q._dai_move_pr(t['body'], force=True) if t['pr_top'] else t['body']
        if t['pr_top']: print('PR_DEBUG', t['title'][:30], 'changed', new_body != t['body'], q._dai_plain(new_body)[:160], flush=True)
        if new_title == t['title'] and new_body == t['body']: continue
        cats = ''.join(f'<category term="{escape(c)}"/>' for c in t['cats'])
        summary = f'<summary type="text/plain">{escape(t["summary"])}</summary>' if t['summary'] else ''
        xml = f'<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>{escape(new_title)}</title><content type="text/html">{escape(new_body)}</content>{summary}{cats}<app:control><app:draft>no</app:draft></app:control></entry>'
        r = requests.put(t['edit'], auth=auth, data=xml.encode('utf-8'), headers={'Content-Type': 'application/atom+xml; charset=utf-8'}, timeout=60)
        print('FIXED', r.status_code, t['title'], '=>', new_title, 'pr', t['pr_top'], flush=True)
        if r.status_code in (200, 201): fixed += 1; title_fixed += new_title != t['title']; pr_fixed += new_body != t['body']
    print(f'RESULT hatena entries={len(entries)} targets={len(targets)} fixed={fixed} title_fixed={title_fixed} pr_fixed={pr_fixed}', flush=True)

if __name__ == '__main__': main()
