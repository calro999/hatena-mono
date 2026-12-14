import pathlib
p = pathlib.Path('repair_hatena2.py')
s = p.read_text(encoding='utf-8')
s = s.replace('IchibaItem/Search/20220601', 'IchibaItem/Search/20260401')
old = '        r = requests.get(RAKUTEN_API_URL, params=params, timeout=20)'
new = '        headers = {"Authorization": f"Bearer {os.getenv(\'RAKUTEN_ACCESS_KEY\', \'\')}", "Origin": "https://mono-repo.hatenablog.jp", "Referer": "https://mono-repo.hatenablog.jp/"}\n        r = requests.get(RAKUTEN_API_URL, params=params, headers=headers, timeout=20)'
assert old in s, 'get line not found'
s = s.replace(old, new)
p.write_text(s, encoding='utf-8')
print('fix8 applied')
