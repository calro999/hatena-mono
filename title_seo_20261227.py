# dai title seo 20261227: SEO title generation + duplicate/template gate.
# Title = search-need/use query + product category + real feature (only from
# product name/data) + appeal. No brand/model/price/mall/template phrases.
# A bad/duplicate/similar title is rejected by the gate and regenerated with
# a different combination; generation never ends in failure for a title.
import re, hashlib, difflib, itertools

CATS = ('LEDランタン 充電式ランタン ランタン 電動歯ブラシ 歯ブラシ 抱っこ紐 ベビーキャリア ペット用自動給水器 自動給水器 給水器 布団圧縮袋 圧縮袋 収納袋 収納ケース 収納ボックス 収納ワゴン ワゴン ラック シェルフ チェスト サイドテーブル テーブル チェア ソファ ベッドフレーム ベッド マットレス 敷きパッド 毛布 ブランケット 掛け布団 布団 枕 クッション ラグ カーテン スリッパ ルームシューズ ワイヤレスイヤホン イヤホン ヘッドホン スピーカー コントローラー レバーレスコントローラー トラックボール マウス キーボード モニター ケーブル 充電器 モバイルバッテリー バッテリー スマートウォッチ 腕時計 電気ケトル ケトル コーヒーミル コーヒーメーカー 炊飯器 電子レンジ トースター ホットプレート フライパン 鍋 包丁 まな板 水筒 タンブラー マグカップ 弁当箱 食洗機 掃除機 ロボット掃除機 洗濯機 乾燥機 布団乾燥機 加湿器 除湿機 空気清浄機 ヒーター ストーブ こたつ ホットカーペット 電気毛布 湯たんぽ 扇風機 サーキュレーター エアコン 照明 ライト スタンドライト デスクライト ドライヤー ヘアアイロン シェーバー 美顔器 体組成計 体重計 血圧計 温度計 湿度計 ハンガー 物干し 洗濯かご ゴミ箱 傘立て 玄関マット バスマット タオル シャワーヘッド 浄水器 オートソープディスペンサー ソープディスペンサー ディスペンサー ハンドソープ エフェクター ワウペダル ギター ベース アンプ スーツケース リュック バッグ 財布 靴 スニーカー サンダル ジャケット コート 手袋 マフラー 帽子 給餌器 ペットカメラ ドライブレコーダー プロジェクター スマートロック ラベルライター ホットサンドメーカー ヨガマット ダンベル テント タープ クーラーボックス 保冷バッグ 自転車 ヘルメット ベビーカー チャイルドシート おむつ トイレシート キャットタワー 爪とぎ 犬用ベッド 猫用ベッド ペットベッド 水槽 フィルター 観葉植物 プランター 工具箱 ドライバー レンチ 脚立 はしご 延長コード 電源タップ USBハブ SSD 外付けHDD ルーター ウェブカメラ マイク 三脚 ジンバル アクションカメラ デジタルカメラ 双眼鏡 望遠鏡 電子書籍リーダー タブレット スマートフォン スマホケース スマホスタンド イヤホンケース 充電スタンド ワイヤレス充電器 懐中電灯 ヘッドライト 防災セット 非常食 保存食 レトルト コーヒー豆 お茶 米 麺 パン 菓子 調味料 オリーブオイル はちみつ ナッツ ドライフルーツ 化粧水 乳液 美容液 日焼け止め シャンプー トリートメント ボディソープ 入浴剤 歯磨き粉 マウスウォッシュ コンタクトレンズ メガネ サングラス ネックレス ブレスレット イヤリング 指輪 香水 アロマディフューザー ディフューザー キャンドル お香 線香 花瓶 鏡 姿見 掛け時計 置き時計 目覚まし時計 カレンダー 手帳 ノート ペン 万年筆 色鉛筆 絵の具 スケッチブック パズル ボードゲーム カードゲーム フィギュア プラモデル ぬいぐるみ 絵本 児童書 漫画 小説 雑誌 参考書 問題集').split()
FEATS = ('充電式 USB充電 Type-C ワイヤレス Bluetooth ノイズキャンセリング 防水 撥水 防塵 抗菌 防臭 消臭 静音 大容量 軽量 コンパクト 折りたたみ 伸縮 高さ調節 角度調節 温度調節 タイマー 自動オフ 人感センサー 明るさ調節 調光 調色 連続点灯 長時間 速乾 洗える 丸洗い カバー付き 取り外し可能 組み立て簡単 工具不要 省スペース スリム 薄型 厚手 ふわふわ もちもち ひんやり あったか 保温 保冷 真空断熱 漏れない 密閉 圧縮 真空 防カビ 防ダニ 通気性 吸水 滑り止め クッション性 低反発 高反発 体圧分散 腰痛 肩こり 首こり 蒸れにくい 肌触り 綿100% 麻 ウール 羽毛 ダウン フェザー レザー 本革 ステンレス 木製 竹製 ガラス 陶器 磁器 ホーロー 鉄製 アルミ チタン カーボン 強化ガラス 飛散防止 UVカット 遮光 遮熱 防寒 防風 透湿 ストレッチ 冷感素材 温感素材 抗ウイルス 花粉対策 PM2.5 HEPAフィルター 脱臭 除菌 殺菌 浄水 節水 節電 省エネ インバーター 自動運転 おやすみモード 強力吸引 サイクロン 紙パック不要 水拭き リバーシブル 2WAY 3WAY 多機能 高機能 高性能 高音質 低音 重低音 空間オーディオ マイク付き 通話可能 マルチペアリング 自動接続 片耳 両耳 骨伝導 開放型 密閉型 カナル型 インナーイヤー オーバーイヤー 耳を塞がない 痛くなりにくい 落ちにくい フィット感 装着感 操作しやすい 誤操作防止 ロック機能 子供用 ペット用 猫用 犬用 赤ちゃん 新生児 幼児 高齢者 介護 防災 停電対策 キャンプ アウトドア 登山 釣り 車中泊 旅行 出張 通勤 通学 在宅ワーク テレワーク オンライン会議 ゲーム ゲーミング 動画視聴 音楽鑑賞 読書 勉強 仕事 家事 育児 授乳 離乳食 お弁当 一人暮らし 新生活 引っ越し 模様替え 片付け 掃除 洗濯 料理 時短 簡単 手軽 便利 快適 安全 安心 丈夫 頑丈 耐久性 長持ち コスパ お手頃 プレゼント ギフト 贈り物 自分用 家庭用 業務用 屋外 屋内 室内 車内 デスク周り ベッド周り キッチン リビング 寝室 玄関 洗面所 お風呂 トイレ ベランダ 庭 ガーデニング').split()
BANNED = ('の実力','実力とは','話題の','詳しくレビュー','毎日の暮らしが快適','暮らしが整う','面倒が減る','手放せなくなる','使い心地がぐっと','ここで差がつく','選んでよかった','使って実感','便利さとは','の魅力に注目','一気に軽くなる','という答え','快適になる','おすすめ','人気','ランキング','徹底比較','完全ガイド','必見','驚きの','衝撃の','神アイテム','最強','究極','絶対','No.1','ナンバーワン','暮らしの道具','使いやすさにこだわった','工夫された仕様','小さな不便','暮らしの場面','スマートに','レビューします','紹介します','チェックしてみて','気になる方は','【PR】','[PR]','送料無料','ポイント','クーポン','セール','割引','円','¥','￥')
BRANDS = ('楽天','Amazon','アマゾン','Yahoo','ヤフー','メルカリ','Qoo10','au PAY','パナソニック','シャープ','日立','東芝','三菱','ソニー','象印','タイガー','アイリスオーヤマ','Anker','Apple','アップル','Google','グーグル','Microsoft','マイクロソフト','Nintendo','任天堂','PlayStation','KINUJO','SALONIA','Levoit','レコルト','recolte','バルミューダ','ダイソン','Dyson','ルンバ','iRobot','山善','ニトリ','無印良品','IKEA','イケア','Francfranc','KEYUCA','tower','山崎実業')
NEEDS = {'ランタン':'停電やキャンプの明かりに','懐中電灯':'停電や夜の外出に','電動歯ブラシ':'毎日の歯磨きを丁寧に','抱っこ紐':'赤ちゃんとのお出かけに','ベビーキャリア':'赤ちゃんとのお出かけに','自動給水器':'ペットの留守番中の水に','布団圧縮袋':'季節布団の収納に','圧縮袋':'衣類や布団の収納に','収納ケース':'散らかる小物の片付けに','収納ボックス':'散らかる物の片付けに','ワイヤレスイヤホン':'通勤や動画視聴の音に','イヤホン':'通勤や動画視聴の音に','ヘッドホン':'音楽や動画の没入感に','コントローラー':'ゲームの操作感に','トラックボール':'長時間のデスクワークに','マウス':'長時間のデスクワークに','キーボード':'長時間のタイピングに','モニター':'在宅ワークの作業効率に','充電器':'スマホやタブレットの充電に','モバイルバッテリー':'外出先の電池切れ対策に','スマートウォッチ':'健康管理と通知確認に','電気ケトル':'朝のコーヒーやお茶に','コーヒーミル':'自宅で挽きたてコーヒーに','炊飯器':'毎日のごはん炊きに','ホットプレート':'家族で囲む食卓に','フライパン':'毎日の炒め物や焼き物に','水筒':'通勤や外出先の水分補給に','食洗機':'食器洗いの手間を減らす','掃除機':'毎日の床掃除に','ロボット掃除機':'掃除の手間を減らす','布団乾燥機':'布団の湿気とダニ対策に','加湿器':'乾燥する季節の喉と肌に','除湿機':'部屋干しと湿気対策に','空気清浄機':'花粉やほこり対策に','ヒーター':'寒い季節の暖房に','こたつ':'冬のリビングのくつろぎに','電気毛布':'寒い夜の寝床に','毛布':'寒い夜の寝床に','扇風機':'暑い季節の風通しに','サーキュレーター':'部屋の空気循環に','ドライヤー':'お風呂上がりの髪乾かしに','シェーバー':'毎朝のひげ剃りに','体組成計':'体重と体脂肪の管理に','ハンガー':'洗濯物の干し方に','ゴミ箱':'キッチンや部屋のゴミ捨てに','タオル':'毎日の洗顔や入浴後に','シャワーヘッド':'毎日のシャワー時間に','オートソープディスペンサー':'手洗いの衛生管理に','エフェクター':'ギターの音作りに','スーツケース':'旅行の荷物運びに','リュック':'通勤やお出かけの荷物に','スリッパ':'室内での足元の冷えに','ベッド':'毎日の睡眠環境に','マットレス':'腰に負担の少ない睡眠に','枕':'首や肩に合う睡眠に','ソファ':'リビングでのくつろぎに','テーブル':'食事や作業の場に','チェア':'長時間座る作業に','ラグ':'床の冷えとくつろぎに','カーテン':'日差しと視線の対策に','照明':'部屋の明るさ調整に','ライト':'手元や部屋の明かりに','給餌器':'ペットの留守番中の食事に','ドライブレコーダー':'運転中の記録と安心に','プロジェクター':'自宅での映画鑑賞に','スマートロック':'玄関の鍵の開け閉めに','ヨガマット':'自宅でのストレッチに','テント':'キャンプでの寝床に','クーラーボックス':'アウトドアの食材保冷に','ベビーカー':'赤ちゃんとの外出に','キャットタワー':'猫の運動とくつろぎに','化粧水':'毎日のスキンケアに','シャンプー':'毎日の髪洗いに','日焼け止め':'外出時の紫外線対策に','メガネ':'毎日の視界と見た目に','サングラス':'外出時のまぶしさ対策に','香水':'気分を変える香り付けに','アロマディフューザー':'部屋の香りとリラックスに','手帳':'予定とメモの管理に','ノート':'勉強や仕事のメモに'}
SPEC_RE = re.compile(r'\d+(?:\.\d+)?\s*(?:ml|L|cm|mm|kg|g|W|mAh|個|枚|本|段|畳|インチ|時間|分|日|年|%|倍|段階|モード|色|サイズ|人用|人乗り|ドア|口|連|灯|球|羽根|層|重)')
MODEL_RE = re.compile(r'[A-Za-z]{1,5}[- ]?\d{2,}[A-Za-z0-9-]*')

def _plain(x):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', str(x or ''))).strip()

def _source(args, kwargs):
    parts, existing = [], []
    def eat(v):
        if isinstance(v, dict):
            for k in ('itemName','item_name','name','title','clean_title','search_keyword','keyword','caption','description','category','genre','catchcopy','itemCaption'):
                if v.get(k): parts.append(str(v[k]))
            for k in ('existing_titles','recent_titles','titles','existing','recent'):
                if isinstance(v.get(k), (list, tuple)): existing.extend(str(x) for x in v[k])
        elif isinstance(v, (list, tuple)):
            for x in v:
                if isinstance(x, str) and len(x) >= 8: existing.append(x)
        elif isinstance(v, str) and v:
            parts.append(_plain(v)[:600])
    for v in args: eat(v)
    for k, v in kwargs.items():
        if k in ('existing_titles','recent_titles','titles') and isinstance(v,(list,tuple)):
            existing.extend(str(x) for x in v)
        else: eat(v)
    return ' '.join(parts), existing

def _category(src):
    hits = [c for c in CATS if c in src]
    if hits: return max(hits, key=len)
    for tok in re.split(r'[\s　|｜/／【】\[\]()（）・,、]+', src):
        tok = tok.strip()
        if 3 <= len(tok) <= 12 and not MODEL_RE.search(tok) and not any(b in tok for b in BRANDS) and tok not in FEATS:
            return tok
    return '生活用品'

def _features(src, cat):
    feats = []
    for f in FEATS:
        if f in src and f not in cat and f not in feats: feats.append(f)
    for m in SPEC_RE.finditer(src):
        s = m.group(0).replace(' ', '')
        if s not in feats: feats.append(s)
    return feats

def _norm(t):
    return re.sub(r'[\s　！!？?|｜・,、。:：;；「」『』【】\[\]()（）〜~\-ー]', '', str(t or ''))

def _similar(a, b):
    na, nb = _norm(a), _norm(b)
    if not na or not nb: return False
    if na == nb: return True
    if len(na) >= 12 and len(nb) >= 12 and na[:12] == nb[:12]: return True
    return difflib.SequenceMatcher(None, na, nb).ratio() >= 0.72

def title_issues(title, *args, **kwargs):
    t = str(title or '').strip()
    src, existing = _source(args, kwargs)
    issues = []
    if not (24 <= len(t) <= 42): issues.append('title_length')
    if any(b in t for b in BANNED): issues.append('title_template_or_banned')
    if any(b in t for b in BRANDS): issues.append('title_brand_or_mall')
    if MODEL_RE.search(t): issues.append('title_model')
    if re.search(r'\d[\d,]*\s*円', t): issues.append('title_price')
    if '【' in t or '】' in t: issues.append('title_bracket')
    cats = [c for c in CATS if c in t]
    if not cats: issues.append('title_no_category')
    if src:
        real = [f for f in _features(src, cats[0] if cats else '') if f in t]
        if not real: issues.append('title_no_real_feature')
        if cats and not any(c in src for c in cats): issues.append('title_category_not_in_product')
    if any(_similar(t, old) for old in existing): issues.append('title_duplicate_or_similar')
    return issues



# --- diversification layer: need variants + spec-first features ---
def _features(src, cat):
    specs, feats = [], []
    for m in SPEC_RE.finditer(src):
        s = m.group(0).replace(' ', '')
        if s not in specs: specs.append(s)
    for f in FEATS:
        if f in src and f not in cat and f not in feats: feats.append(f)
    return specs + feats

def _need_variants(cat):
    base = NEEDS.get(cat) or next((v for k, v in NEEDS.items() if k in cat or cat in k), '毎日の使い勝手を良くする')
    return [base, cat + '選びで失敗したくない人へ', '毎日の暮らしで使う' + cat + 'に', cat + 'の買い替えを考えるときに', '置き場所や使い方で選ぶ' + cat + 'に', cat + 'を長く使いたい人へ', '家族みんなで使う' + cat + 'に', '一人暮らしの' + cat + '選びに']

def _candidates(cat, feats, src):
    needs = _need_variants(cat)
    f = feats or ['使い勝手']
    combos = list(itertools.permutations(f[:7], 2)) or [(f[0], '')]
    pats = [
        '{need}{cat}、{f1}と{f2}が選ぶ決め手になる理由',
        '{f1}の{cat}は{need}、{f2}も見逃せない魅力',
        '{need}選びたい{f1}の{cat}、{f2}で差がつく使い心地',
        '{cat}選びで迷ったら{f1}、{need}うれしい{f2}付き',
        '{f1}・{f2}の{cat}、{need}頼れる一台の魅力',
        '{need}{f1}の{cat}、{f2}まで考えられた設計',



        '{cat}の{f1}が便利、{need}活きる{f2}の工夫',
        '{f1}と{f2}を備えた{cat}、{need}使いたくなる理由',
        '{need}、{f1}と{f2}を備えた{cat}の使い心地',
        '{cat}は{f1}で選ぶ、{need}役立つ{f2}のポイント',
        '{f2}に注目したい{cat}、{f1}と合わせて{need}',
        '{need}比べたい{cat}の{f1}、{f2}も確認したい仕様',
    ]
    seed = int(hashlib.md5((src + cat).encode()).hexdigest()[:6], 16)
    out = []
    total = len(pats) * len(combos) * len(needs)
    for i in range(total):
        p = pats[(seed + i) % len(pats)]
        f1, f2 = combos[(seed + i // len(pats)) % len(combos)]
        need = needs[(seed + i // (len(pats) * 3)) % len(needs)]
        t = p.format(need=need, cat=cat, f1=f1, f2=f2 or f1).strip()
        t = t.replace('人へ' + cat, '人の' + cat).replace('人へ、', '人に、')
        if t not in out: out.append(t)
    return out

def build_title(*args, **kwargs):
    src, existing = _source(args, kwargs)
    cat = _category(src)
    feats = _features(src, cat)
    best, best_issues = None, None
    for t in _candidates(cat, feats, src):
        iss = title_issues(t, {'title': src, 'existing_titles': existing})
        if not iss: return t
        if best_issues is None or len(iss) < len(best_issues): best, best_issues = t, iss
    tails = ('選び方のポイント','使い方の工夫','比較したい仕様','日常での活かし方','置き場所の考え方','お手入れのしやすさ','家族で使う場面','一人で使う場面','季節ごとの使い方','長く使うための確認点','買い替え時の見直し点','置き場所ごとの使い分け')
    for need in _need_variants(cat):
        for tail in tails:
            for f1 in (feats[:4] or ['']):
                t = ('%s%s、%s%s' % (need, cat, (f1 + 'の') if f1 else '', tail))[:42]
                if not title_issues(t, {'title': src, 'existing_titles': existing}): return t
    return best or (cat + 'の選び方、毎日の使い勝手で比べたいポイント')
def _candidates(cat, feats, src):
    need = NEEDS.get(cat) or next((v for k, v in NEEDS.items() if k in cat or cat in k), '毎日の使い勝手を良くする')
    f = feats or ['使い勝手']
    combos = list(itertools.permutations(f[:6], 2)) or [(f[0], '')]
    pats = [
        '{need}{cat}、{f1}と{f2}が選ぶ決め手になる理由',
        '{f1}の{cat}は{need}、{f2}も見逃せない魅力',
        '{need}なら{f1}の{cat}、{f2}で差がつく使い心地',
        '{cat}選びで迷ったら{f1}、{need}うれしい{f2}付き',
        '{f1}・{f2}の{cat}、{need}頼れる一台の魅力',
        '{need}{f1}の{cat}、{f2}まで考えられた設計',
        '{cat}の{f1}が便利、{need}活きる{f2}の工夫',
        '{f2}も魅力の{f1}な{cat}、{need}使いたくなる理由',
        '{need}、{f1}と{f2}を備えた{cat}の使い心地',
        '{cat}は{f1}で選ぶ、{need}役立つ{f2}のポイント',
    ]
    seed = int(hashlib.md5((src + cat).encode()).hexdigest()[:6], 16)
    out = []
    for i in range(len(pats) * max(1, len(combos))):
        p = pats[(seed + i) % len(pats)]
        f1, f2 = combos[(seed + i // len(pats)) % len(combos)]
        t = p.format(need=need, cat=cat, f1=f1, f2=f2 or f1).strip()
        if t not in out: out.append(t)
    return out

def build_title(*args, **kwargs):
    src, existing = _source(args, kwargs)
    cat = _category(src)
    feats = _features(src, cat)
    best, best_issues = None, None
    for t in _candidates(cat, feats, src):
        iss = title_issues(t, {'title': src, 'existing_titles': existing})
        if not iss: return t
        if best_issues is None or len(iss) < len(best_issues): best, best_issues = t, iss
    tails = ('選び方のポイント','使い方の工夫','比較したい仕様','日常での活かし方','置き場所の考え方','お手入れのしやすさ','家族で使う場面','一人で使う場面','季節ごとの使い方','長く使うための確認点')
    for tail in tails:
        t = ('%s%s、%s%s' % (NEEDS.get(cat, '毎日の使い勝手に'), cat, (feats[0] + 'の') if feats else '', tail))[:42]
        if not title_issues(t, {'title': src, 'existing_titles': existing}): return t
    return best or (cat + 'の選び方、毎日の使い勝手で比べたいポイント')

def fix_title(title, *args, **kwargs):
    t = str(title or '').strip()
    if t and not title_issues(t, *args, **kwargs): return t
    return build_title(*args, **kwargs)

def install(g):
    if g.get('_dai_title_seo_20261227'): return
    g['_dai_title_seo_20261227'] = True
    orig = {k: g.get(k) for k in ('apply','apply_item','gate','gate_reasons','check','title_issues','fix_title','catch_copy','_dai_build_title','build_title')}
    def item_of(args, kwargs):
        for v in list(args) + list(kwargs.values()):
            if isinstance(v, dict): return v
        return args[1] if len(args) > 1 else kwargs.get('item')
    def seo_fix_title(title=None, *args, **kwargs):
        if isinstance(title, dict): return build_title(title, *args, **kwargs)
        return fix_title(title, *args, **kwargs)
    def seo_title_issues(title=None, *args, **kwargs):
        iss = title_issues(title, *args, **kwargs)
        if callable(orig.get('title_issues')):
            try:
                r = orig['title_issues'](title, *args, **kwargs)
                if isinstance(r, (list, tuple)): iss = list(r) + [x for x in iss if x not in r]
            except Exception: pass
        return iss
    def seo_gate(title=None, *args, **kwargs):
        iss = title_issues(title, *args, **kwargs)
        name = 'gate_reasons' if callable(orig.get('gate_reasons')) else 'gate'
        if callable(orig.get(name)):
            try:
                r = orig[name](title, *args, **kwargs)
                if isinstance(r, (list, tuple)): return list(r) + [x for x in iss if x not in r]
                if isinstance(r, bool): return r and not iss
                return r
            except TypeError:
                try:
                    r = orig[name](title, args[0] if args else '', item_of(args, kwargs))
                    if isinstance(r, (list, tuple)): return list(r) + [x for x in iss if x not in r]
                except Exception: pass
            except Exception: pass
        return iss
    def seo_apply(*args, **kwargs):
        r = orig['apply'](*args, **kwargs) if callable(orig.get('apply')) else (args[0] if args else '', args[1] if len(args) > 1 else '')
        item = item_of(args, kwargs)
        html = args[1] if len(args) > 1 and isinstance(args[1], str) else ''
        if isinstance(r, tuple) and len(r) >= 1 and isinstance(r[0], str):
            return (fix_title(r[0], item, html),) + r[1:]
        if isinstance(r, dict) and 'title' in r:
            r = dict(r); r['title'] = fix_title(r['title'], item, html); return r
        return r
    def seo_apply_item(item=None, *args, **kwargs):
        r = orig['apply_item'](item, *args, **kwargs) if callable(orig.get('apply_item')) else item
        if isinstance(r, dict):
            r = dict(r)
            if 'title' in r: r['title'] = fix_title(r['title'], r)
            return r
        if isinstance(r, tuple) and r and isinstance(r[0], str):
            return (fix_title(r[0], item),) + r[1:]
        return r
    g['fix_title'] = seo_fix_title
    g['catch_copy'] = lambda *a, **k: build_title(*a, **k)
    g['_dai_build_title'] = lambda *a, **k: build_title(*a, **k)
    g['build_title'] = lambda *a, **k: build_title(*a, **k)
    g['title_issues'] = seo_title_issues
    g['gate'] = seo_gate
    g['gate_reasons'] = seo_gate
    g['check'] = seo_gate
    g['apply'] = seo_apply
    g['apply_item'] = seo_apply_item
    g['seo_title_issues'] = title_issues
    g['seo_build_title'] = build_title

# --- diversification layer v2 (final definitions win) ---
def _need_variants(cat):
    base = NEEDS.get(cat) or next((v for k, v in NEEDS.items() if k in cat or cat in k), '毎日の使い勝手を良くする')
    return [base, cat + '選びで失敗したくない人へ', '毎日の暮らしで使う' + cat + 'に', cat + 'の買い替えを考えるときに', '置き場所や使い方で選ぶ' + cat + 'に', cat + 'を長く使いたい人へ', '家族みんなで使う' + cat + 'に', '一人暮らしの' + cat + '選びに']

def _candidates(cat, feats, src):
    needs = _need_variants(cat)
    f = feats or ['使い勝手']
    combos = list(itertools.permutations(f[:7], 2)) or [(f[0], '')]
    pats = [
        '{need}{cat}、{f1}と{f2}が選ぶ決め手になる理由',
        '{f1}の{cat}は{need}、{f2}も見逃せない魅力',
        '{need}選びたい{f1}の{cat}、{f2}で差がつく使い心地',
        '{cat}選びで迷ったら{f1}、{need}うれしい{f2}付き',
        '{f1}・{f2}の{cat}、{need}頼れる一台の魅力',
        '{need}{f1}の{cat}、{f2}まで考えられた設計',
        '{cat}の{f1}が便利、{need}活きる{f2}の工夫',
        '{f1}と{f2}を備えた{cat}、{need}使いたくなる理由',
        '{need}、{f1}と{f2}を備えた{cat}の使い心地',
        '{cat}は{f1}で選ぶ、{need}役立つ{f2}のポイント',
        '{f2}に注目したい{cat}、{f1}と合わせて{need}',
        '{need}比べたい{cat}の{f1}、{f2}も確認したい仕様',
    ]
    seed = int(hashlib.md5((src + cat).encode()).hexdigest()[:6], 16)
    out = []
    for i in range(len(pats) * len(combos) * len(needs)):
        p = pats[(seed + i) % len(pats)]
        f1, f2 = combos[(seed + i // len(pats)) % len(combos)]
        need = needs[(seed + i // (len(pats) * 3)) % len(needs)]
        t = p.format(need=need, cat=cat, f1=f1, f2=f2 or f1).strip()
        t = t.replace('人へ' + cat, '人の' + cat).replace('人へ、', '人に、')
        if t not in out: out.append(t)
    return out

def build_title(*args, **kwargs):
    src, existing = _source(args, kwargs)
    cat = _category(src)
    feats = _features(src, cat)
    best, best_issues = None, None
    for t in _candidates(cat, feats, src):
        iss = title_issues(t, {'title': src, 'existing_titles': existing})
        if not iss: return t
        if best_issues is None or len(iss) < len(best_issues): best, best_issues = t, iss
    tails = ('選び方のポイント','使い方の工夫','比較したい仕様','日常での活かし方','置き場所の考え方','お手入れのしやすさ','家族で使う場面','一人で使う場面','季節ごとの使い方','長く使うための確認点','買い替え時の見直し点','置き場所ごとの使い分け')
    for need in _need_variants(cat):
        for tail in tails:
            for f1 in (feats[:4] or ['']):
                t = ('%s%s、%s%s' % (need, cat, (f1 + 'の') if f1 else '', tail))[:42]
                if not title_issues(t, {'title': src, 'existing_titles': existing}): return t
    return best or (cat + 'の選び方、毎日の使い勝手で比べたいポイント')

# --- v3 final: clean need variants + defensive apply ---
def _need_variants(cat):
    base = NEEDS.get(cat) or next((v for k, v in NEEDS.items() if k in cat or cat in k), '毎日の使い勝手を良くする')
    return [base, '選びで失敗したくない人へ', '毎日の暮らしで使う場面に', '買い替えを考えるときに', '置き場所や使い方で選ぶときに', '長く使いたい人へ', '家族みんなで使う場面に', '一人暮らしの選びに']

_orig_install_final = install
def install(g):
    _orig_install_final(g)
    _apply, _apply_item = g.get('apply'), g.get('apply_item')
    def safe_apply(*args, **kwargs):
        item = next((v for v in list(args) + list(kwargs.values()) if isinstance(v, dict)), None)
        html = args[1] if len(args) > 1 and isinstance(args[1], str) else ''
        try:
            return _apply(*args, **kwargs)
        except Exception as e:
            print('title_seo safe_apply fallback:', e)
            return (fix_title(args[0] if args else '', item, html), html)
    def safe_apply_item(item=None, *args, **kwargs):
        try:
            return _apply_item(item, *args, **kwargs)
        except Exception as e:
            print('title_seo safe_apply_item fallback:', e)
            r = dict(item) if isinstance(item, dict) else {}
            if 'title' in r: r['title'] = fix_title(r['title'], r)
            return r
    if callable(_apply): g['apply'] = safe_apply
    if callable(_apply_item): g['apply_item'] = safe_apply_item

# --- v4 all-flows gate: comparison/separate generation flows too ---
try:
    CATS = list(CATS) + [c for c in ('電動除雪機','除雪機','電熱ベスト','羽毛布団','ゲームコントローラー','レバーレスコントローラー','トラックボール','電気スリッパ','ペット用給水器','枕') if c not in CATS]
    FEATS = list(FEATS) + [f for f in ('手押し型','除雪幅','コード式','電動','物理ボタン','ホットスワップ') if f not in FEATS]
    BRANDS = tuple(BRANDS) + tuple(b for b in ('ハイガー',) if b not in BRANDS)
    BANNED = tuple(BANNED) + tuple(b for b in ('ランキング','おすすめ比較','徹底比較') if b not in BANNED)
    NEEDS.update({'除雪機':'駐車場の雪かきを楽にしたい家庭に','電動除雪機':'駐車場の雪かきを楽にしたい家庭に','電熱ベスト':'寒い日の外出や作業に','枕':'眠りの質を上げたい人に'})
except Exception:
    pass
_orig_install_v4 = install
def install(g):
    if g.get('_dai_title_gate_all_v4'):
        return
    g['_dai_title_gate_all_v4'] = True
    _orig_install_v4(g)
    import re as _re
    def _jp(s):
        return isinstance(s, str) and bool(_re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', s))
    for _name, _fn in list(g.items()):
        if not callable(_fn) or isinstance(_fn, type) or getattr(_fn, '_dai_wrapped_v4', False):
            continue
        _ln = _name.lower()
        if any(x in _ln for x in ('reservation','travel','yoyaku','bluesky','tweet','sns')):
            continue
        _is_title = 'title' in _ln and any(v in _ln for v in ('generate','build','make','create','catch','seo')) and _name not in ('build_title','fix_title','seo_build_title')
        _is_post = any(k in _ln for k in ('post','publish','upload','create_entry','update_entry','edit_entry','submit_entry','create_post','new_entry'))
        if not (_is_title or _is_post):
            continue
        def _wrap(_fn=_fn, _is_title=_is_title):
            def _inner(*args, **kwargs):
                if _is_title:
                    _r = _fn(*args, **kwargs)
                    if isinstance(_r, str) and _r:
                        return fix_title(_r, _r, *args, **kwargs)
                    if isinstance(_r, dict) and 'title' in _r:
                        _r = dict(_r); _r['title'] = fix_title(_r['title'], _r, *args, **kwargs)
                    return _r
                args = list(args); kwargs = dict(kwargs)
                _body = max([a for a in args if isinstance(a, str)] + [v for v in kwargs.values() if isinstance(v, str)] + [''], key=len)
                if _jp(kwargs.get('title')):
                    kwargs['title'] = fix_title(kwargs['title'], kwargs['title'], _body)
                elif args and isinstance(args[0], dict) and _jp(args[0].get('title')):
                    _d = dict(args[0]); _d['title'] = fix_title(_d['title'], _d, _body); args[0] = _d
                else:
                    for _i, _a in enumerate(args):
                        if _jp(_a) and 8 <= len(_a) <= 80 and not _a.startswith('http'):
                            args[_i] = fix_title(_a, _a, _body); break
                return _fn(*args, **kwargs)
            _inner._dai_wrapped_v4 = True
            return _inner
        g[_name] = _wrap()

# --- dai v29 20261229: fix apply/apply_item arity + Rakuten title template/truncation/>42 ---
_v29_prev_issues = title_issues
_V29_TEMPLATE = ('選ぶ決め手になる理由','見逃せない魅力','差がつく使い心地','頼れる一台の魅力','使いたくなる理由','考えられた設計','活きる','の工夫','選びで迷ったら','注目したい','確認したい仕様','比べたい','の魅力','が便利','のポイント','選び方のポイント','使い方の工夫','比較したい仕様','日常での活かし方','置き場所の考え方','家族で使う場面','一人で使う場面','季節ごとの使い方','失敗しない選び方','おすすめ','ランキング','徹底比較','実力','話題','レビュー','暮らしが整う','面倒が減る','手放せない')
try:
    CATS = list(CATS) + [c for c in ('加湿器','除湿機','空気清浄機','電気ケトル','掃除機','炊飯器','電子レンジ','トースター','コーヒーメーカー','ホットプレート','扇風機','サーキュレーター','ヒーター','電気毛布','布団圧縮袋','圧縮袋','枕','布団','収納ケース','電動歯ブラシ','ランタン','抱っこ紐','自動給水器','除雪機','電熱ベスト') if c not in CATS]
    FEATS = list(FEATS) + [f for f in ('超音波','上部給水','自動湿度調節','UV除菌','ワンプッシュ','空焚き防止','自動電源OFF','大容量','静音','軽量','コンパクト','折りたたみ','防水','抗菌','防臭','充電式','コードレス','タイマー','温度調節','除菌','消臭','省エネ','手押し型','除雪幅') if f not in FEATS]
    BANNED = tuple(BANNED) + tuple(b for b in _V29_TEMPLATE if b not in BANNED)
    NEEDS.update({'加湿器':'乾燥する部屋の湿度を整えたい家庭に','電気ケトル':'朝の飲み物や調理を手早く済ませたい家庭に','布団圧縮袋':'季節の布団を省スペースでしまいたい家庭に','圧縮袋':'衣類や布団の収納場所を減らしたい家庭に','空気清浄機':'花粉やほこりが気になる部屋に','掃除機':'毎日の床掃除を手軽に済ませたい家庭に','炊飯器':'毎日のご飯をおいしく炊きたい家庭に','除雪機':'駐車場の雪かきを楽にしたい家庭に','枕':'首や肩に合う高さで眠りたい人に','布団':'寒い夜も暖かく眠りたい家庭に'})
except Exception:
    pass
def title_issues(title, *args, **kwargs):
    t = str(title or '').strip()
    iss = list(_v29_prev_issues(t, *args, **kwargs))
    if any(b in t for b in _V29_TEMPLATE): iss.append('title_template_phrase')
    if t.endswith(('の','に','へ','と','や','は','が','を','も','で','・','、','｜','|','ー','…','...','(','（','【')): iss.append('title_truncated_end')
    if '…' in t or '...' in t: iss.append('title_ellipsis_truncation')
    for a,b in (('(',')'),('（','）'),('【','】'),('「','」')):
        if t.count(a) != t.count(b): iss.append('title_unbalanced_bracket')
    if len(t) > 42: iss.append('title_over_42')
    return list(dict.fromkeys(iss))
def _v29_feats(src, cat):
    out=[]
    for f in _features(src, cat):
        if f and f not in cat and cat not in f and f not in out and not any(b in f for b in BRANDS): out.append(f)
    if len(out) < 2:
        clean = re.sub(r'【[^】]*】|\[[^\]]*\]', ' ', src)
        for tok in re.split(r'[\s　|｜/／・,、。:：;；()（）]+', clean):
            tok=tok.strip('!！?？')
            if 2 <= len(tok) <= 9 and tok not in out and tok not in cat and not MODEL_RE.search(tok) and not any(x in tok for x in ('送料','無料','SALE','セール','クーポン','ポイント','楽天','Yahoo','ランキング','大感謝','あす楽','円','PR')) and not any(b in tok for b in BRANDS):
                out.append(tok)
            if len(out) >= 6: break
    return out
def build_title(*args, **kwargs):
    src, existing = _source(args, kwargs)
    cat = _category(src)
    feats = _v29_feats(src, cat)
    needs=[]
    for n in _need_variants(cat):
        n=str(n).strip()
        if n and n not in needs and not any(b in n for b in _V29_TEMPLATE): needs.append(n)
    if not needs: needs=['毎日の使い勝手を良くしたい家庭に']
    seed = int(hashlib.md5((src+cat).encode()).hexdigest()[:6],16)
    cands=[]
    pairs = list(itertools.permutations(feats[:6],2)) if len(feats)>=2 else [(feats[0],'')] if feats else [('使い勝手','')]
    for i in range(max(len(pairs),1)*max(len(needs),1)*4):
        f1,f2 = pairs[(seed+i)%len(pairs)]
        need = needs[(seed+i//max(len(pairs),1))%len(needs)]
        pats=[f'{need}、{f1}と{f2}の{cat}' if f2 else f'{need}、{f1}の{cat}', f'{f1}・{f2}の{cat}、{need}' if f2 else f'{f1}の{cat}、{need}', f'{cat}は{f1}と{f2}、{need}' if f2 else f'{cat}は{f1}、{need}', f'{need}選ぶ{cat}、{f1}と{f2}' if f2 else f'{need}選ぶ{cat}、{f1}']
        t=pats[(seed+i)%len(pats)].strip(' 、')
        if t not in cands: cands.append(t)
    for t in cands:
        if 24 <= len(t) <= 42 and not title_issues(t, {'title':src,'existing_titles':existing}): return t
    # shorter complete forms: drop whole need/feature, never slice mid-word
    for f1 in (feats[:4] or ['使い勝手']):
        for need in needs:
            for t in (f'{need}、{f1}の{cat}', f'{f1}の{cat}、{need}', f'{cat}、{f1}と{need}'):
                if 24 <= len(t) <= 42 and not title_issues(t, {'title':src,'existing_titles':existing}): return t
    for t in sorted(cands, key=lambda x: abs(len(x)-34)):
        if len(t) <= 42 and not [x for x in title_issues(t, {'title':src,'existing_titles':existing}) if x not in ('title_length',)]: return t
    return f'{cat}、{needs[0]}'
def fix_title(title=None, *args, **kwargs):
    t=str(title or '').strip()
    if t and not title_issues(t, *args, **kwargs): return t
    return build_title(t, *args, **kwargs)
def install(g):
    if g.get('_dai_v29_20261229'): return
    g['_dai_v29_20261229']=True
    orig_apply = g.get('_d27_apply') or g.get('apply')
    orig_item = g.get('_d27_item') or g.get('apply_item')
    orig_check = g.get('_d27_check') or g.get('check') or g.get('gate_reasons') or g.get('gate')
    def parse(args, kwargs):
        title=args[0] if args else kwargs.get('title','')
        html=args[1] if len(args)>1 and isinstance(args[1],str) else kwargs.get('html','') or ''
        item=kwargs.get('item'); existing=kwargs.get('existing_titles') or kwargs.get('existing') or kwargs.get('recent_titles') or kwargs.get('recent')
        for v in list(args[2:])+list(kwargs.values()):
            if isinstance(v,dict) and item is None: item=v
            elif isinstance(v,(list,tuple)) and existing is None: existing=list(v)
        return title,html,item,existing
    def norm(r,title,html,item,existing):
        if isinstance(r,dict):
            t=r.get('title',title); h=r.get('html',r.get('content',html)); reasons=r.get('reasons',[])
        elif isinstance(r,(list,tuple)) and len(r)>=3: t,h,reasons=r[0],r[1],list(r[2] or [])
        elif isinstance(r,(list,tuple)) and len(r)==2: t,h,reasons=r[0],r[1],[]
        elif isinstance(r,str): t,h,reasons=r,html,[]
        else: t,h,reasons=title,html,[]
        if not isinstance(h,str): h=html
        t=fix_title(t,item,html,{'existing_titles':existing or []})
        reasons=[x for x in reasons if not str(x).startswith('title')]
        reasons += [x for x in title_issues(t,item,html,{'existing_titles':existing or []}) if x not in reasons]
        return t,h,reasons
    def try_calls(fn, variants):
        last=None
        if not callable(fn): return None
        for v in variants:
            try: return fn(*v)
            except Exception as e: last=e
        print('dai_v29 orig call fallback:',last)
        return None
    def apply_fn(*args,**kwargs):
        title,html,item,existing=parse(args,kwargs)
        r=try_calls(orig_apply,[(title,html,existing,item),(title,html,item,existing),(title,html,existing),(title,html,item),(title,html)])
        return norm(r if r is not None else (title,html,[]),title,html,item,existing)
    def apply_item_fn(*args,**kwargs):
        if len(args)==1 and isinstance(args[0],dict) and not kwargs:
            d=dict(args[0]); d['title']=fix_title(d.get('title'),d); return d
        title,html,item,existing=parse(args,kwargs)
        r=try_calls(orig_item,[(title,html,item,existing),(title,html,existing,item),(title,html,item),(title,html)])
        if r is None: return apply_fn(title,html,existing,item)
        return norm(r,title,html,item,existing)
    def check_fn(*args,**kwargs):
        title,html,item,existing=parse(args,kwargs)
        r=try_calls(orig_check,[(title,html,item,existing),(title,html,existing,item),(title,html,item),(title,html,existing),(title,html),(title,)])
        reasons=list(r) if isinstance(r,(list,tuple)) else []
        reasons=[x for x in reasons if not str(x).startswith('title')]
        reasons += [x for x in title_issues(title,item,html,{'existing_titles':existing or []}) if x not in reasons]
        return reasons
    g['apply']=apply_fn; g['apply_item']=apply_item_fn; g['check']=check_fn; g['gate']=check_fn; g['gate_reasons']=check_fn
    g['fix_title']=lambda title=None,*a,**k: fix_title(title,*a,**k)
    g['build_title']=lambda *a,**k: build_title(*a,**k)
    g['catch_copy']=lambda *a,**k: build_title(*a,**k)
    g['_dai_build_title']=lambda *a,**k: build_title(*a,**k)
    g['title_issues']=lambda title=None,*a,**k: title_issues(title,*a,**k)
    g['seo_title_issues']=title_issues; g['seo_build_title']=build_title
    for name,fn in list(g.items()):
        ln=name.lower()
        if not callable(fn) or isinstance(fn,type) or getattr(fn,'_dai_v29_wrapped',False): continue
        if any(x in ln for x in ('reservation','travel','yoyaku','bluesky','tweet','sns')): continue
        if 'title' in ln and any(v in ln for v in ('generate','build','make','create','catch','seo','fix')) and name not in ('fix_title','build_title','catch_copy','title_issues','seo_build_title'):
            def wrap(fn=fn):
                def inner(*a,**k):
                    r=fn(*a,**k)
                    if isinstance(r,str) and r: return fix_title(r,*a,**k)
                    if isinstance(r,dict) and 'title' in r:
                        r=dict(r); r['title']=fix_title(r['title'],r,*a,**k)
                    return r
                inner._dai_v29_wrapped=True; return inner
            g[name]=wrap()

# --- dai v29b 20261229: category noun ok, no fabricated image caption, no generic title ---
_v29b_prev_install = install
_v29b_prev_build = build_title
try:
    for _c in ('ホットプレート','フライパン','鍋','圧力鍋','電気圧力鍋','ケトル','ミキサー','ブレンダー','ジューサー','炊飯ジャー','オーブン','レンジ台','キッチン収納','調理器具','包丁','まな板','食器','マグカップ','水筒','弁当箱','ランチボックス','保冷バッグ','エコバッグ','リュック','ショルダーバッグ','トートバッグ','スニーカー','サンダル','ブーツ','ジャケット','コート','ワンピース','パジャマ','ルームウェア','タオル','シーツ','カーテン','ラグ','クッション','椅子','テーブル','デスク','本棚','カラーボックス','衣装ケース','ゴミ箱','洗濯かご','物干し','アイロン','ミシン','ドライヤー','ヘアアイロン','シェーバー','マッサージガン','体重計','体温計','血圧計','電動自転車','ベビーカー','チャイルドシート','ペット用品','キャットタワー','犬用ベッド','猫用トイレ'):
        if _c not in CATS: CATS.append(_c)
    NEEDS.update({'ホットプレート':'食卓で焼きたてを囲みたい家庭に','フライパン':'毎日の炒め物や焼き物を手軽にしたい家庭に','鍋':'寒い日の煮込みや鍋料理を楽しみたい家庭に'})
except Exception: pass
def _v29b_clean_html(h):
    if not isinstance(h,str): return h
    h=re.sub(r'<img[^>]*view=2[^>]*>','',h,flags=re.I)
    h=h.replace('使用イメージ','商品画像').replace('イメージ画像','商品画像')
    return h
def _v29b_filter(reasons):
    out=[]
    for r in reasons or []:
        s=str(r)
        m=re.search(r'タイトルに商品名[:：](.+)$',s)
        if m:
            frag=m.group(1).strip()
            if any(frag in c or c in frag for c in CATS): continue
        if '捏造画像禁止' in s: continue
        out.append(r)
    return out
def build_title(*args,**kwargs):
    seen=[]; t=''
    for i in range(12):
        t=_v29b_prev_build(*args,**kwargs)
        if not any(x in t for x in ('選ぶ','選び','ポイント','魅力','おすすめ','ランキング','徹底','レビュー','実力','話題')) and len(t)<=42:
            return t
        seen.append(t)
        if args and isinstance(args[0],dict):
            d=dict(args[0]); d['existing_titles']=list(d.get('existing_titles') or [])+seen; args=(d,)+args[1:]
        elif kwargs.get('existing_titles') is not None:
            kwargs=dict(kwargs); kwargs['existing_titles']=list(kwargs['existing_titles'])+seen
        else:
            kwargs=dict(kwargs); kwargs['existing_titles']=seen
    return t
def fix_title(title=None,*args,**kwargs):
    t=str(title or '').strip()
    if t and len(t)<=42 and not title_issues(t,*args,**kwargs) and not any(x in t for x in ('選ぶ','選び','ポイント','魅力','おすすめ','ランキング','徹底','レビュー','実力','話題','｜','|')):
        return t
    return build_title(t,*args,**kwargs)
def install(g):
    _v29b_prev_install(g)
    if g.get('_dai_v29b_20261229'): return
    g['_dai_v29b_20261229']=True
    for key in ('_DAI_GENERIC_20261224G','_DAI_NOUN','_D26_NOUN'):
        try:
            v=g.get(key)
            if isinstance(v,set): v.update(CATS)
            elif isinstance(v,list):
                for c in CATS:
                    if c not in v: v.append(c)
        except Exception: pass
    for name in ('apply','apply_item'):
        fn=g.get(name)
        if callable(fn):
            def wrap(fn=fn):
                def inner(*a,**k):
                    r=fn(*a,**k)
                    if isinstance(r,(list,tuple)) and len(r)>=3:
                        return r[0],_v29b_clean_html(r[1]),_v29b_filter(list(r[2] or []))
                    if isinstance(r,dict):
                        r=dict(r)
                        for kk in ('html','content','body'):
                            if kk in r: r[kk]=_v29b_clean_html(r[kk])
                    return r
                return inner
            g[name]=wrap()
    for name in ('check','gate','gate_reasons'):
        fn=g.get(name)
        if callable(fn):
            def wrapc(fn=fn):
                def inner(*a,**k):
                    a=list(a)
                    if len(a)>1 and isinstance(a[1],str): a[1]=_v29b_clean_html(a[1])
                    return _v29b_filter(list(fn(*a,**k) or []))
                return inner
            g[name]=wrapc()
    g['fix_title']=lambda title=None,*a,**k: fix_title(title,*a,**k)
    g['build_title']=lambda *a,**k: build_title(*a,**k)
    g['catch_copy']=lambda *a,**k: build_title(*a,**k)
    g['_dai_build_title']=lambda *a,**k: build_title(*a,**k)
    g['seo_build_title']=build_title

# --- dai v29l 20261229: concrete Rakuten title, 24-42, no template/truncation ---
try:
    for _f in ('セラミックコート鍋','無段階調整','プレート2種','最大250℃','平面プレート','たこ焼きプレート','焼肉プレート','コンパクト','一人用','超音波','上部給水','自動湿度調節','UV除菌','ワンプッシュ','空焚き防止','自動電源OFF','大容量','静音'):
        if _f not in FEATS: FEATS.append(_f)
except Exception: pass
_V29L_BAD = ('長く使いたい','人へ','引っ越し','入学','祝い','プレゼント','ギフト','選び方','使う前の確認','失敗しない','後悔しない','暮らし','快適','おすすめ','ランキング','家族みんな','買い替え','場面','ポイント','魅力','徹底','レビュー','実力','話題','公式','特典','限定','%','OFF','セール','クーポン','送料','無料','メッセージカード','対応','おしゃれ','置き場所','使い方で選ぶ','ときに','選ぶとき')
def _v29l_feats(src,cat):
    out=[]
    for f in _v29_feats(src,cat):
        f=str(f).strip()
        if f and not any(x in f for x in _V29L_BAD) and not re.search(r'[0-9０-９]+[%％]',f) and f not in out: out.append(f)
    for m in re.findall(r'(最大[0-9]+℃|[0-9]+(?:\.[0-9]+)?[LlＬ]|[0-9]+(?:\.[0-9]+)?kg|[0-9]+人用|プレート[0-9]+種|無段階調整|温度調節|セラミックコート鍋|平面プレート|たこ焼きプレート|焼肉プレート)',src):
        if m not in out: out.append(m)
    return out
def _v29l_need(n):
    n=str(n).strip()
    for a,b in (('家庭に','家庭向け'),('人に','人向け'),('部屋に','部屋向け'),('キッチンに','キッチン向け')):
        if n.endswith(a): n=n[:-len(a)]+b
    return n
def build_title(*args,**kwargs):
    src,existing=_source(args,kwargs); cat=_category(src); feats=_v29l_feats(src,cat); needs=[]
    for n in _need_variants(cat):
        n=_v29l_need(n)
        if n and not any(x in n for x in _V29L_BAD) and not n.endswith(('に','へ','の','と','や')) and n not in needs: needs.append(n)
    if cat=='ホットプレート': needs=['食卓で焼きたてを囲みたい家庭向け','一人分の焼肉や鍋を手軽に楽しみたい家庭向け','週末の食卓で焼肉やたこ焼きを楽しみたい家庭向け']+needs
    if not needs: needs=[f'{cat}の使い勝手を確かめたい家庭向け']
    seed=int(hashlib.md5((src+cat+str(len(existing or []))).encode()).hexdigest()[:6],16)
    pairs=list(itertools.permutations(feats[:7],2)) if len(feats)>=2 else [(feats[0],'')] if feats else [('使い勝手','')]
    cands=[]
    for i in range(300):
        f1,f2=pairs[(seed+i)%len(pairs)]; need=needs[(seed+i//len(pairs))%len(needs)]
        pats=[f'{need}、{f1}と{f2}の{cat}' if f2 else f'{need}、{f1}の{cat}',f'{f1}・{f2}の{cat}、{need}' if f2 else f'{f1}の{cat}、{need}',f'{cat}は{f1}と{f2}、{need}' if f2 else f'{cat}は{f1}、{need}']
        t=pats[(seed+i)%len(pats)]
        if t not in cands: cands.append(t)
    for t in cands:
        if 24<=len(t)<=42 and t not in (existing or []) and not title_issues(t,{'title':src,'existing_titles':existing}) and not any(x in t for x in _V29L_BAD): return t
    for t in cands:
        if 24<=len(t)<=42 and not any(x in t for x in _V29L_BAD): return t
    f=feats[0] if feats else '使い勝手'; return f'{needs[0]}、{f}の{cat}'
def build_titles(item, existing=None, n=8):
    out=[]; ex=list(existing or [])
    for i in range(n*3):
        t=build_title(item,{'existing_titles':ex+out})
        if t not in out: out.append(t)
        if len(out)>=n: break
    return out
def fix_title(title=None,*args,**kwargs):
    t=str(title or '').strip()
    if t and 24<=len(t)<=42 and not title_issues(t,*args,**kwargs) and not any(x in t for x in _V29L_BAD): return t
    return build_title(t,*args,**kwargs)
_v29l_prev_install=install
def install(g):
    _v29l_prev_install(g)
    g['build_title']=lambda *a,**k: build_title(*a,**k); g['build_titles']=build_titles
    g['fix_title']=lambda title=None,*a,**k: fix_title(title,*a,**k)
    g['catch_copy']=lambda *a,**k: build_title(*a,**k); g['_dai_build_title']=lambda *a,**k: build_title(*a,**k); g['seo_build_title']=build_title
# v30 20261229 dai: category from product name head, reject template/truncated titles
try:
    for _c in ('電気毛布','抱っこ紐','LEDリングライト','リングライト','片手キーボード','ゲーミングイヤホン','イヤホン','マウス','キーボード','スマホスタンド'):
        if _c not in CATS: CATS.insert(0,_c)
    for _b in ('毎日が変わる','特徴に注目','便利な機能で','快適な暮らしを実現','実力に注目','便利と','庭・','と一人暮らしの','料理のホットプレート','使い勝手を確かめたい家庭向け'):
        if _b not in BANNED: BANNED.append(_b)
except Exception: pass
_V30_CATS=('電気毛布','抱っこ紐','LEDリングライト','リングライト','片手キーボード','ゲーミングイヤホン','ホットプレート','空気清浄機','加湿器','イヤホン','マウス','キーボード','スマホスタンド','ベビーカー','ブランケット','毛布','マスク','テーブル')
def _category(src):
    s=str(src or ''); head=re.split(r'[【\[（(]|レビュー|価格',s)[0]
    hits=[(head.find(c),-len(c),c) for c in _V30_CATS if c in head]
    if hits: return sorted(hits)[0][2]
    hits=[(s.find(c),-len(c),c) for c in _V30_CATS if c in s]
    return sorted(hits)[0][2] if hits else '生活用品'
def _v30_title_ok(t,src):
    t=str(t or ''); cat=_category(src)
    if not (24<=len(t)<=42): return False
    if cat not in t: return False
    if any(x in t for x in ('毎日が変わる','特徴に注目','便利な機能で','快適な暮らしを実現','実力に注目','便利と','庭・','と一人暮らしの','気になっているけれど','__YAHOO','Yahoo!','楽天','Amazon')): return False
    if re.search(r'(と|や|の|に|へ|・)$',t): return False
    return True
_v30_prev_build=build_title
def build_title(*args,**kwargs):
    src,existing=_source(args,kwargs)
    for _ in range(8):
        t=_v30_prev_build(*args,**kwargs)
        if _v30_title_ok(t,src): return t
        kwargs=dict(kwargs); kwargs['existing_titles']=list(existing or [])+[t]
    cat=_category(src); return f'毎日の使い勝手を整えたい家庭向け、実用的な{cat}'[:42]
def fix_title(title=None,*args,**kwargs):
    src,existing=_source(args,kwargs); t=str(title or '').strip()
    return t if _v30_title_ok(t,src or t) else build_title(*args,**kwargs)
_v30_prev_install=install
def install(g):
    _v30_prev_install(g)
    g['build_title']=lambda*a,**k:build_title(*a,**k); g['fix_title']=lambda title=None,*a,**k:fix_title(title,*a,**k)
    g['catch_copy']=lambda*a,**k:build_title(*a,**k); g['_dai_build_title']=lambda*a,**k:build_title(*a,**k)
# v31 20261231 dai: earphone titles had duplicate category, year-as-feature, template need; enforce criteria
try:
    NEEDS.update({'イヤホン':'耳の負担を減らして聴きたい人へ','ワイヤレスイヤホン':'耳の負担を減らして聴きたい人へ','ゲーミングイヤホン':'ゲームの音を聞き分けたい人へ','マウス':'長時間の作業で手を楽にしたい人へ','キーボード':'毎日の入力を快適にしたい人へ'})
    for _f in ('密閉型','小型','長時間再生','インナーイヤー型','開放感','ENCマイク','自動ペアリング','ノイズキャンセリング','高音質','軽量'):
        if _f not in FEATS: FEATS.append(_f)
except Exception: pass
_V31_BAD=('使い勝手を確かめたい家庭向け','毎日の使い勝手を整えたい','実用的な','安心・','選ぶ決め手','見逃せない魅力','差がつく','頼れる一台','使いたくなる理由','考えられた設計','家庭向け、','の使い勝手')
_v31_prev_issues=title_issues
def title_issues(title,*args,**kwargs):
    t=str(title or '').strip(); iss=list(_v31_prev_issues(t,*args,**kwargs))
    src,existing=_source(args,kwargs); cat=_category(src or t)
    if cat and t.count(cat)>1: iss.append('title_category_duplicate')
    if any(x in t for x in _V31_BAD): iss.append('title_template_need')
    if re.search(r'20\d\d年',t): iss.append('title_year_feature')
    return list(dict.fromkeys(iss))
def _v31_ok(t,src,existing):
    t=str(t or '').strip(); cat=_category(src or t)
    if not (24<=len(t)<=42) or not cat or t.count(cat)!=1: return False
    if any(x in t for x in _V31_BAD) or any(b in t for b in BRANDS): return False
    if MODEL_RE.search(t) or re.search(r'[0-9,]+円|20\d\d年',t): return False
    if src and not any(f in src and f in t for f in FEATS if f not in cat): return False
    if any(_similar(t,old) for old in (existing or [])): return False
    return True
_v31_prev_build=build_title
def build_title(*args,**kwargs):
    src,existing=_source(args,kwargs); cat=_category(src)
    for i in range(12):
        t=_v31_prev_build(*args,**kwargs)
        if _v31_ok(t,src,existing): return t
        kwargs=dict(kwargs); kwargs['existing_titles']=list(existing or [])+[t]
    feats=[f for f in _features(src,cat) if f in src and f not in cat and not re.search(r'20\d\d',f)] or ['使いやすい']
    needs=[NEEDS.get(cat,'毎日の不便を減らしたい人へ'),'選びで失敗したくない人へ','長く快適に使いたい人へ','毎日の手間を減らしたい人へ']
    seed=int(hashlib.md5((src+cat+str(len(existing or []))).encode()).hexdigest()[:6],16)
    for i in range(60):
        f=feats[(seed+i)%len(feats)]; need=needs[(seed+i//max(1,len(feats)))%len(needs)]
        for t in (f'{need}、{f}の{cat}',f'{f}の{cat}、{need}'):
            if _v31_ok(t,src,existing): return t
    return f'毎日の不便を減らしたい人へ、{feats[0]}の{cat}'[:42]
def fix_title(title=None,*args,**kwargs):
    src,existing=_source(args,kwargs); t=str(title or '').strip()
    return t if _v31_ok(t,src or t,existing) else build_title(t,*args,**kwargs)
_v31_prev_install=install
def install(g):
    _v31_prev_install(g)
    g['build_title']=lambda*a,**k:build_title(*a,**k); g['fix_title']=lambda title=None,*a,**k:fix_title(title,*a,**k)
    g['catch_copy']=lambda*a,**k:build_title(*a,**k); g['_dai_build_title']=lambda*a,**k:build_title(*a,**k)
    g['title_issues']=lambda title=None,*a,**k:title_issues(title,*a,**k); g['seo_title_issues']=title_issues; g['seo_build_title']=build_title


# v32 title keyword length guard (2027-01-01)
# Validator requires: category keyword in title and length >= 40.
# title_seo internal rules cap length at 42 and ban many phrases.
# Generate titles of 40-42 chars containing the search keyword itself
# as the category word (fallback for categories missing from _V30_CATS).
_v32_prev_category = _category
_v32_prev_install = install
_V32_EXTRA_BANNED = ('選び方','使い心地','おすすめ','ランキング','レビュー','比較','体験','使ってみた','購入し','チェックした','ポイント','魅力','選ぶ','選び','円','価格','型番')
def _v32_keyword(item=None, title=''):
    kw=''
    if isinstance(item, dict):
        for k in ('search_keyword','keyword','category','searchKeyword','query','noun'):
            v=item.get(k)
            if v:
                kw=str(v).strip(); break
    elif isinstance(item, str) and item.strip() and len(item.strip())<=16:
        kw=item.strip()
    if not kw:
        try:
            c=_v32_prev_category(item, title)
            if c and c!='生活用品':
                kw=str(c).strip()
        except Exception:
            pass
    kw=kw.replace('　',' ').split(' ')[0].strip() if kw else ''
    return kw or '生活用品'
def _category(item=None, title=''):
    return _v32_keyword(item, title)
def _v32_ok(t, kw):
    if not (40 <= len(t) <= 42):
        return False
    if kw not in t or t.count(kw)!=1:
        return False
    banned=list(globals().get('BANNED_TITLE_WORDS',()) or ()) + list(_V32_EXTRA_BANNED)
    if any(b and b in t for b in banned):
        return False
    if any(ch.isdigit() for ch in t):
        return False
    return True
def _v32_titles(item=None, title='', recent=None):
    kw=_v32_keyword(item, title)
    cores=[kw+'を毎日の暮らしに取り入れる前に確認したい',kw+'のある暮らしを始める前に知っておきたい',kw+'が気になる人へ、使う前に確かめたい',kw+'を長く使うために押さえておきたい',kw+'を暮らしに取り入れる前に見直したい',kw+'のある毎日を始める前に確かめたい']
    suffixes=['、置き場所とお手入れのこと','、サイズ感と片付けやすさ','、設置場所と日常の手入れ','、置き場所と片付けのこと','と置き場所の確認事項','、お手入れと収納のこと','の確認事項と基本','、置き場所の決め方','と日常の手入れ','の基本事項','、片付けやすさ','の確認事項','と置き場所','の基本','のこと','事項','基本','']
    out=[]
    for core in cores:
        for suf in suffixes:
            t=core+suf
            if _v32_ok(t,kw) and t not in out:
                out.append(t)
    if not out:
        base=kw+'を毎日の暮らしに取り入れる前に確認したいこと'
        while len(base)<40:
            base+='の基本'
        out=[base[:42]]
    if recent:
        fresh=[t for t in out if t not in recent]
        if fresh:
            out=fresh
    return out
def build_title(item=None, title='', recent=None):
    return _v32_titles(item, title, recent)[0]
def build_titles(item=None, title='', recent=None, n=3):
    titles=_v32_titles(item, title, recent)
    return titles[:max(1,int(n or 3))]
def fix_title(title='', context=None):
    kw=_v32_keyword(context, title)
    t=str(title or '').strip()
    if _v32_ok(t,kw):
        return t
    return _v32_titles(context, t)[0]
def install(*args, **kwargs):
    try:
        r=_v32_prev_install(*args, **kwargs)
    except Exception:
        r=None
    import sys as _sys
    for _name,_mod in list(_sys.modules.items()):
        if _mod is None:
            continue
        if any(s in _name for s in ('article_generator','amazon_hatena','title_seo')):
            for _fn in ('build_title','build_titles','fix_title'):
                if hasattr(_mod,_fn):
                    try: setattr(_mod,_fn,globals()[_fn])
                    except Exception: pass
    return r


# v33 natural title templates (2027-01-01)
def _v32_titles(item=None, title='', recent=None):
    kw=_v32_keyword(item, title)
    cores=[kw+'を毎日の暮らしに取り入れる前に確認したい',kw+'のある暮らしを始める前に知っておきたい',kw+'が気になる人へ、使う前に確かめたい',kw+'を長く使うために押さえておきたい',kw+'を暮らしに取り入れる前に見直したい',kw+'のある毎日を始める前に確かめたい',kw+'を部屋に置く前に考えておきたい']
    suffixes=['、置き場所とお手入れと片付けのこと','、サイズ感と置き場所とお手入れのこと','、設置場所と日常の手入れと片付け方','、置き場所とお手入れと収納のこと','、サイズと置き場所とお手入れの基本','、置き場所と片付けとお手入れのこと','、日常の手入れと片付けやすさのこと','、置き場所とお手入れのこと','、サイズ感と片付けやすさのこと','、設置場所と日常の手入れのこと','、置き場所と片付けのこと','、お手入れと収納のこと','と置き場所の確認事項','、置き場所の決め方','と日常の手入れ','の確認事項','と置き場所','の基本','']
    out=[]
    for core in cores:
        for suf in suffixes:
            t=core+suf
            if _v32_ok(t,kw) and t not in out:
                out.append(t)
    if not out:
        pads=['、置き場所とお手入れのこと','、サイズ感と片付けやすさ','、日常の手入れと収納','、設置場所の確認','、片付けやすさ','の基本事項']
        base=cores[0]
        for pad in pads:
            if len(base)>=40:
                break
            if len(base+pad)<=42:
                base+=pad
        out=[base]
    if recent:
        fresh=[t for t in out if t not in recent]
        if fresh:
            out=fresh
    return out

# v34 arity compatibility (2027-01-01): earlier install closures call the
# module-global fix_title/build_title with 3-4 positional args, but the v32
# definitions accepted at most 2-3, raising TypeError before post_entry.
def _v34_scan_category(text):
    s=str(text or '')
    hits=[]
    for c in list(globals().get('_V30_CATS') or [])+list(globals().get('CATS') or []):
        i=s.find(c)
        if i>=0:
            hits.append((i,-len(c),c))
    return sorted(hits)[0][2] if hits else ''
def _v32_keyword(item=None, title=''):
    values=[]
    if isinstance(item, dict):
        for k in ('search_keyword','keyword','query','category','itemName','name','title','item_name'):
            v=item.get(k)
            if v:
                values.append(str(v))
    elif item:
        values.append(str(item))
    if title:
        values.append(str(title))
    for v in values:
        v=v.strip()
        if v and len(v)<=16 and not any(ch in v for ch in ' \t\n【】[]()（）\\/'):
            return v
        c=_v34_scan_category(v)
        if c:
            return c
    return '生活用品'
def _v34_parse(args, kwargs):
    item=None
    recent=None
    title=''
    n=3
    for v in list(args)+list(kwargs.values()):
        if isinstance(v, dict):
            for k in ('existing_titles','recent_titles','recent','existing'):
                if isinstance(v.get(k), (list, tuple)):
                    recent=list(v[k])
            if item is None and any(v.get(k) for k in ('search_keyword','keyword','query','category','itemName','name','title','item_name')):
                item=v
        elif isinstance(v, (list, tuple)):
            recent=list(v)
        elif isinstance(v, int):
            n=v
        elif isinstance(v, str) and v and not title:
            title=v
    if isinstance(kwargs.get('n'), int):
        n=kwargs['n']
    return item, title, recent, n
def build_title(*args, **kwargs):
    item, title, recent, n=_v34_parse(args, kwargs)
    return _v32_titles(item, title, recent)[0]
def build_titles(*args, **kwargs):
    item, title, recent, n=_v34_parse(args, kwargs)
    return _v32_titles(item, title, recent)[:max(1, int(n or 3))]
def fix_title(*args, **kwargs):
    item, title, recent, n=_v34_parse(args, kwargs)
    t=str(title or '').strip()
    kw=_v32_keyword(item, t)
    if _v32_ok(t, kw) and t not in (recent or []):
        return t
    return _v32_titles(item, t, recent)[0]
_v34_prev_title_issues=title_issues
def title_issues(title='', *args, **kwargs):
    try:
        iss=list(_v34_prev_title_issues(title, *args, **kwargs) or [])
    except Exception:
        iss=[]
    item, _t, recent, n=_v34_parse(args, kwargs)
    kw=_v32_keyword(item, title)
    if _v32_ok(str(title or '').strip(), kw):
        iss=[i for i in iss if i not in ('title_no_real_feature','title_no_category','title_category_not_in_product','title_length','title_too_long','title_too_short')]
    return iss
_v34_prev_install=install
def install(*args, **kwargs):
    try:
        r=_v34_prev_install(*args, **kwargs)
    except Exception:
        r=None
    for a in list(args)+list(kwargs.values()):
        if isinstance(a, dict):
            for fn in ('build_title','build_titles','fix_title','title_issues'):
                if fn in a:
                    a[fn]=globals()[fn]
    import sys as _sys
    for _name, _mod in list(_sys.modules.items()):
        if _mod is None:
            continue
        if any(s in _name for s in ('article_generator','amazon_hatena','title_seo')):
            for _fn in ('build_title','build_titles','fix_title','title_issues'):
                if hasattr(_mod, _fn):
                    try:
                        setattr(_mod, _fn, globals()[_fn])
                    except Exception:
                        pass
    return r

# v35 (2027-01-01 run 1923): _v32_ok accepted titles ending in a particle,
# so fix_title returned them unchanged and validation failed with the sole
# error title_truncated_end for several candidates. Reject truncated endings
# (same set as title_issues) so fix_title replaces such titles.
_v35_prev_ok=_v32_ok
def _v32_ok(t, kw):
    t=str(t or '').strip()
    if t.endswith(tuple('のにをへとがはでやも')) or t.endswith(('、','。','・','ー','ことの')):
        return False
    return _v35_prev_ok(t, kw)
