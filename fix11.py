import pathlib
p = pathlib.Path('quality_rules.py')
s = p.read_text(encoding='utf-8')
s = s.replace('    ok, errs = _orig_validate_quality(*args, **kwargs)', '    errs = list(_orig_validate_quality(*args, **kwargs) or [])')
s = s.replace('        errs = list(errs) + ["リスト表記が本文に混入"]\n        ok = False', '        errs = errs + ["リスト表記が本文に混入"]')
s = s.replace('    return ok, errs', '    return errs')
p.write_text(s, encoding='utf-8')
print('fix11 done')
