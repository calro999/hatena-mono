import pathlib, re
def patch(path, pairs):
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old in s:
            s = s.replace(old, new, 1)
            print(path, 'OK', old[:60])
        else:
            print(path, 'MISS', old[:60])
    p.write_text(s, encoding='utf-8')
NL = chr(10)
# 件数定義: 公開15（楽天12+Amazon3）+ Yahoo下書き5
patch('daily_limit.py', [
    ('LIMITS = {"rakuten_main": 9, "amazon": 3, "yahoo": 3}', 'LIMITS = {"rakuten_main": 12, "amazon": 3, "yahoo": 5}'),
    ('"""日次投稿上限の管理（楽天メイン9 + Amazon3 + Yahoo下書き3 = 15/日）"""', '"""日次投稿上限の管理（公開15: 楽天メイン12 + Amazon3 / Yahoo下書き5）"""'),
])
patch('repair_hatena2.py', [
    ('slots = ["rakuten"] * 9 + ["amazon"] * 3', 'slots = ["rakuten"] * 12 + ["amazon"] * 3'),
    ('for i, entry in enumerate(pub[:12]):', 'pub = [e for e in pub if e["categories"]]' + NL + '    for i, entry in enumerate(pub[:15]):'),
    ('for i in range(len(pub), 12):', 'for i in range(len(pub), 15):'),
    ('pub2, _ = today_entries(api)', 'pub2, _ = today_entries(api)' + NL + '    pub2 = [e for e in pub2 if e["categories"]]'),
    ('if len(pub2) != 12 or ok != 12:', 'if ok < 15:'),
    ('need = 3 - len(dr)', 'need = 5 - len(dr)'),
    ('if len(dr) < 3 or ok < 3:', 'if len(dr) < 5 or ok < 5:'),
    ('print(f"構成: 公開{len(pub)}件(目標12) PASS{ok_pub} / 下書き{len(dr)}件(目標3) PASS{ok_dr}")', 'print(f"構成: 公開{len(pub)}件(目標15・予約投稿含む) PASS{ok_pub} / 下書き{len(dr)}件(目標5) PASS{ok_dr}")'),
    ('if ok_pub < 12 or len(dr) < 3 or ok_dr < 3:', 'if ok_pub < 15 or len(dr) < 5 or ok_dr < 5:'),
])
print('fix14 done')
patch('daily_limit.py', [('if actual_pub >= 12:', 'if actual_pub >= 15:')])
