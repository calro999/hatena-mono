# -*- coding: utf-8 -*-
"""fix_poster.pyのインデント/正規表現置換を修正する"""
src = open("fix_poster.py", encoding="utf-8").read()
# regex_sub: 置換文字列中のバックスラッシュをリテラル扱い（\\1 のみグループ参照）
src = src.replace(
    "new, n = re.subn(pattern, repl, src, flags=flags)",
    "new, n = re.subn(pattern, repl if '\\\\1' in repl else (lambda m: repl), src, flags=flags)")
# mode行の後続行インデント（メソッド本文は8）
src = src.replace("\\n    keyword = keyword", "\\n        keyword = keyword")
src = src.replace("\\n    mode = product.get('cta_mode')", "\\n        mode = product.get('cta_mode')")
# LLMテキスト解析ブロックのインデント
pairs = [
    ('"""' + ' '*12 + 'text = gen(prompt)', '"""' + ' '*16 + 'text = gen(prompt)'),
    ('\n' + ' '*12 + 'if text:\n', '\n' + ' '*16 + 'if text:\n'),
    ('\n' + ' '*16 + 'data = self._parse_json(text)', '\n' + ' '*20 + 'data = self._parse_json(text)'),
    ('"""' + ' '*12 + 'text = gen(prompt)', '"""' + ' '*16 + 'text = gen(prompt)'),
    ('\n' + ' '*16 + 'import json as _json', '\n' + ' '*20 + 'import json as _json'),
    ('\n' + ' '*16 + 'm = _re.search', '\n' + ' '*20 + 'm = _re.search'),
    ('\n' + ' '*16 + 'data = _json.loads', '\n' + ' '*20 + 'data = _json.loads'),
    ('"""' + ' '*8 + 'if isinstance(row, (list, tuple))', '"""' + ' '*12 + 'if isinstance(row, (list, tuple))'),
    ('\n' + ' '*12 + 'k, v = str(row[0]), str(row[1])""",', '\n' + ' '*16 + 'k, v = str(row[0]), str(row[1])""",'),
    ('"""' + ' '*8 + 'if isinstance(row, dict):', '"""' + ' '*12 + 'if isinstance(row, dict):'),
    ('\n' + ' '*12 + 'k, v = str(row.get', '\n' + ' '*16 + 'k, v = str(row.get'),
    ('\n' + ' '*8 + 'elif isinstance(row, (list, tuple))', '\n' + ' '*12 + 'elif isinstance(row, (list, tuple))'),
    ('\n' + ' '*12 + 'k, v = str(row[0]), str(row[1])\n', '\n' + ' '*16 + 'k, v = str(row[0]), str(row[1])\n'),
    ('\n' + ' '*8 + 'else:\n' + ' '*12 + 'continue"""', '\n' + ' '*12 + 'else:\n' + ' '*16 + 'continue"""'),
]
for old, new in pairs:
    if old in src:
        src = src.replace(old, new); print("fixed:", old.strip()[:50])
    else:
        print("MISS:", old.strip()[:60])
open("fix_poster.py", "w", encoding="utf-8").write(src)
print("fix_fix done")
