import pathlib, re
p = pathlib.Path('dai_title_pr_fix_20261225.py')
t = p.read_text(encoding='utf-8')
def rep(a, b, n=1):
    global t
    if a in t: t = t.replace(a, b, n); print('patched', a[:50])
    elif b in t: print('already', b[:50])
    else: print('NOT FOUND', a[:70])
rep("_DAI_NOUN += '", "_DAI_NOUN += '布団乾燥機 布団クリーナー ホームベーカリー 電気ポット ケータイマグ ステンレスマグ サンドメーカー 自動調理鍋 レーザーポインター スマートトラッカー モバイルバッテリー 血圧計 オーブンレンジ ヘアドライヤー ")
rep('return b\n_dai_amz_prev', "if any(x in s for x in ('かにの','日々の暮らしを快','に注目、日々の','暮らしの道具選び','暮らしの道具で日々')): b.append('broken_title')\n    if s.endswith(('を快','に注目')): b.append('truncated_title')\n    return b\n_dai_amz_prev")
t2, n = re.subn(r"src = ' '\.join\(str\(item\.get\(x, ''\)\) for x in \([^)]*\)\)", "src = str(item.get('itemName') or item.get('name') or item.get('title') or '')", t, count=1)
print('src regex', n); t = t2
rep("cat = _dai_category(src + ' ' + str(title or ''))", "cat = _dai_category(src) if src else _dai_category(str(title or ''))")
rep("'人感センサー 自動オフ", "'ツインノズル ダニ対策 人感センサー 自動オフ")
rep("('乾燥機','洗濯物の乾きにくさを解消')", "('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('乾燥機','洗濯物の乾きにくさを解消')")
rep('return t[:38]', "ok=[x for x in tmpl if 24<=len(x)<=40] or sorted(tmpl,key=len); return ok[len(src)%len(ok)]")
rep("FEATURES = '", "FEATURES = 'ツインノズル ダニ対策 ")
rep("src = t['summary'] + ' ' + q._dai_plain(t['body'])[:1200]", "src = t['summary'] + ' ' + ' '.join(t['cats'])")
rep('return title[:38]', "ok=[x for x in tmpl if 24<=len(x)<=40] or sorted(tmpl,key=len); return ok[len(t['title'])%len(ok)]")
if "('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('乾燥機','洗濯物の乾きにくさを解消して部屋干し" not in t:
    rep("('乾燥機','洗濯物の乾きにくさを解消して部屋干し", "('布団乾燥機','布団の湿気とダニをまとめてケアできる'),('乾燥機','洗濯物の乾きにくさを解消して部屋干し")
p.write_text(t, encoding='utf-8')
print('fix4 done')

rep("if s.endswith(('を快','に注目'))", "if s.endswith(('を快','に注目','眠りたい','楽しみたい','ほっとする','豊かになる','持ち歩きたい','整えたい','見直したい','やわらげたい'))")
p.write_text(t, encoding='utf-8')
print('fix4b done')



