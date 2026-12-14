import pathlib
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
flatten = ('        def _flat(v):' + NL +
           '            import ast as _ast' + NL +
           '            if isinstance(v, str):' + NL +
           '                v = v.strip()' + NL +
           '                if v.startswith("["):' + NL +
           '                    try: v = _ast.literal_eval(v)' + NL +
           '                    except Exception: return [v]' + NL +
           '                else: return [v] if v else []' + NL +
           '            out = []' + NL +
           '            for x in (v or []):' + NL +
           '                out.extend(_flat(x) if isinstance(x, str) and x.strip().startswith("[") else [str(x)])' + NL +
           '            return [x for x in out if x and x.strip()]')
patch('article_generator.py', [
    ('llm_title = (data.get("title") or "").strip()', 'llm_title = (data.get("title") or "").strip()' + NL + '        product["llm_failed"] = bool(data.get("_fallback")) or len(llm_title) < 12' + NL + flatten),
    ('merits = data.get("merits") or []', 'merits = _flat(data.get("merits") or [])'),
    ('demerits = data.get("demerits") or []', 'demerits = _flat(data.get("demerits") or [])'),
    ('summary = data.get("summary") or ""', 'summary = data.get("summary") or ""' + NL + '        if summary and not summary.rstrip().endswith("。") and "。" in summary:' + NL + '            summary = summary[:summary.rfind("。") + 1]'),
    ('spec_rows = [r for r in spec_rows if str(r.get("item", "")).strip() not in ("型番", "取得日", "情報取得日") and str(r.get("value", "")).strip() not in ("", "0円")]', 'spec_rows = [r for r in spec_rows if str(r.get("item", "")).strip() not in ("型番", "取得日", "情報取得日") and str(r.get("value", "")).strip() not in ("", "0円")]' + NL + '        if not any(str(r.get("item", "")).strip() == "カテゴリー" for r in spec_rows):' + NL + '            spec_rows.append({"item": "カテゴリー", "value": product.get("category") or "暮らしの雑貨"})'),
])
# quality_rules: リストリテラル混入を不合格にするラッパーを末尾に追加
p = pathlib.Path('quality_rules.py')
s = p.read_text(encoding='utf-8')
if '_orig_validate_quality' not in s:
    s += NL + NL + '_orig_validate_quality = validate_quality' + NL
    s += 'def validate_quality(*args, **kwargs):' + NL
    s += '    ok, errs = _orig_validate_quality(*args, **kwargs)' + NL
    s += '    html = args[1] if len(args) > 1 else kwargs.get("html", "")' + NL
    s += '    if "[\'" in html or \'["\' in html:' + NL
    s += '        errs = list(errs) + ["リスト表記が本文に混入"]' + NL
    s += '        ok = False' + NL
    s += '    return ok, errs' + NL
    p.write_text(s, encoding='utf-8')
    print('quality_rules wrapper added')
print('fix10 done')
