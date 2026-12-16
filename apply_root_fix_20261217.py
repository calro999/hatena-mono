import re


def main():
    path = "article_generator.py"
    s = open(path, encoding="utf-8").read()
    assert "_root_fix_20261217" in s
    if "ROOT_FIX_V7" in s:
        print("already applied v7")
        return
    orig = s
    s = s.replace("- conclusion: 向いている人と向いていない人を両方含む結論文", "- conclusion: 向いている人と向いていない人を両方含む結論文（300〜400字）")
    s = s.replace("- merits: 性能が良いと何が嬉しいかが伝わる具体的なメリット3つ（スペック羅列にしない）", "- merits: 性能が良いと何が嬉しいかが伝わる具体的なメリット3つ（各150〜200字。スペック羅列にしない）")
    s = s.replace("- demerits: 正直なデメリット2つ", "- demerits: 正直なデメリット2つ（各120〜180字）")
    s = s.replace("- compatibility: 設置/使用条件の注意点", "- compatibility: 設置/使用条件の注意点（200〜300字）")
    s = s.replace("- faq: 実際の質問と回答を3組。価格/送料、保証/返品、サイズ/設置確認など", "- faq: 実際の質問と回答を3組（回答は各120〜180字）。価格/送料、保証/返品、サイズ/設置確認など")
    s = s.replace("- summary: まとめ", "- summary: まとめ（300〜400字）")
    s = s.replace('"maxOutputTokens": 2000', '"maxOutputTokens": 4096')
    s = s.replace('q_cnt = len(re.findall(r"Q\\.", html))', 'q_cnt = len(re.findall(r"Q\\d?\\.", html))')
    cleanup = '''        # ROOT_FIX_V7: FAQ exactly 3, strip shop-name contamination
        _qp = html.rsplit("<h2>よくある質問（FAQ）</h2>", 1)
        if len(_qp) == 2:
            _h, _f = _qp
            _h = re.sub(r"<h3[^>]*>\\s*Q\\d?\\..*?</h3>\\s*<p[^>]*>\\s*A\\d?\\..*?</p>", "", _h, flags=re.S)
            _h = re.sub(r"<p[^>]*>\\s*(?:<b[^>]*>)?\\s*[QA]\\d?\\..*?</p>", "", _h, flags=re.S)
            _h = _h.replace("Q.", "質問：").replace("Q．", "質問：")
            _seen = [0]
            def _keep3(m):
                _seen[0] += 1
                return "Q." if _seen[0] <= 3 else "質問："
            _f = re.sub(r"Q\\.", _keep3, _f)
            html = _h + "<h2>よくある質問（FAQ）</h2>" + _f
        html = html.replace("楽天市場店", "取扱店")
        title = title.replace("楽天市場店", "").strip()
'''
    anchor = "        return title, html\n"
    assert anchor in s, "return anchor not found"
    s = s.replace(anchor, cleanup + anchor, 1)
    assert s != orig
    open(path, "w", encoding="utf-8").write(s)
    print("root fix v7 applied")


if __name__ == "__main__":
    main()
