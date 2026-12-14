# -*- coding: utf-8 -*-
"""fix4の改行リテラル問題を修正して実行"""
src = open("fix4.py", encoding="utf-8").read()
old = 'r\'article_content = article_content \\+ "\\\\n" \\+ r_cta\\n\''
new = 'r"article_content = article_content \\+ .*?r_cta\\n"'
if old in src:
    src = src.replace(old, new); print("fix4 corrected extra-cta pattern")
else:
    print("fix4 correction MISS")
    # フォールバック: 該当行を丸ごと置換
    lines = src.splitlines(True)
    for i, ln in enumerate(lines):
        if "article_content = article_content" in ln and "r_cta" in ln and "repls" not in ln:
            lines[i] = '     r"article_content = article_content \\+ .*?r_cta\\n"),\n'
            print("fallback line replaced", i)
    src = "".join(lines)
exec(src, globals())
print("fix5 done")
