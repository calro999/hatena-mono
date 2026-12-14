import pathlib,re
p=pathlib.Path('draft_poster.py');s=p.read_text(encoding='utf-8')
s=s.replace('placeholder_affiliate_url=target_item.get("url", "")','placeholder_affiliate_url="__YAHOO_AFFILIATE_URL__"')
s=s.replace('time.sleep(3)','time.sleep(POST_INTERVAL_SEC)')
p.write_text(s,encoding='utf-8')
q=pathlib.Path('quality_rules.py');t=q.read_text(encoding='utf-8')
if '"スペック","叶える"' not in t:
 t=t.replace('"ランキング"','"ランキング","スペック","叶える","使い勝手","解説","注意点","向く人","私の"',1)
 q.write_text(t,encoding='utf-8')
print('FIX3_DONE')
