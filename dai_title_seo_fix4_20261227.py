# dai title seo fix4 20261227: explicit titles for fallback/brand leftovers,
# based on each article's real product data (checked in dai Chrome).
import time, requests
from xml.sax.saxutils import escape
import dai_title_seo_fix2_20261227 as fix2

TITLES = {
 '2026/12/27/151731': 'ホテル仕様の枕で眠りたい人に、日本製プレミアム枕のふわふわ感',
 '2026/12/27/090536': '磨き残しが気になる人に、回転式の電動歯ブラシで毎日の歯磨きを丁寧に',
 '2026/12/27/060537': '新生児から使える抱っこ紐、4通りの抱き方でお出かけが楽になる',
 '2026/12/26/151314': '髪を早く乾かしたい人に、大風量で速乾のヘアドライヤーと保証の安心',
 '2026/12/26/135834': '工事不要の食洗機、2.5Lタンク式で賃貸キッチンの洗い物を時短',
 '2026/12/26/120537': '掃除の手間を減らすロボット掃除機、回転モップの水拭きと自動ゴミ収集',
 '2026/12/26/090232': '家族分のバスタオルを揃える、60×120cmマイクロファイバー10枚セット',
 '2026/12/26/060000': 'ゲームの足音を聞き分けたい人に、50mmドライバーの有線ゲーミングヘッドセット',
 '2026/12/26/030000': 'アイロン台なしでシワ伸ばし、かけたまま使える3wayスチームアイロン650g',
 '2026/12/26/010000': '布団2組を同時に乾かす布団乾燥機、マット不要ダブルホースとダニ対策モード',
}
# effector article (chorus/vibrato) matched by current title
BY_TITLE = {
 '610gのエフェクターは長く使いたい人に、多機能も見逃せない魅力': 'ギターの音に揺らぎを加えるエフェクター、コーラスとビブラートの610g',
}

items, auth = fix2.hatena_collect()
print('scope', len(items))
fixed = 0
for it in items:
    new = None
    for suffix, t in TITLES.items():
        if it['url'].endswith(suffix): new = t
    new = BY_TITLE.get(it['title'], new)
    if not new or new == it['title']:
        continue
    cats = ''.join('<category term="%s"/>' % escape(c, {'"': '&quot;'}) for c in it['cats'])
    xml = '<?xml version="1.0" encoding="utf-8"?><entry xmlns="http://www.w3.org/2005/Atom" xmlns:app="http://www.w3.org/2007/app"><title>%s</title><content type="text/x-markdown">%s</content>%s<app:control><app:draft>no</app:draft></app:control></entry>' % (escape(new), escape(it['body']), cats)
    r = requests.put(it['id'], auth=auth, data=xml.encode('utf-8'), headers={'Content-Type': 'application/xml'}, timeout=60)
    print('PUT', r.status_code, it['title'], '=>', new, it['url'])
    if r.status_code in (200, 201): fixed += 1
    time.sleep(1)
print('RESULT hatena explicit fixed=%d' % fixed)
