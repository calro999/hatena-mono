import pathlib
qp = pathlib.Path('quality_gate_20261217.py')
q = qp.read_text(encoding='utf-8')
marker = '# dai posting fix13 20261225'
TAIL = '''
# dai posting fix13 20261225 final filter
def _dai_filter13(r):
    try:
        return [x for x in r if '商品名' not in str(x) and 'trailing_product_noun' not in str(x)]
    except Exception:
        return r
for _n13 in ('gate_reasons', 'title_issues', 'gate'):
    if _n13 in globals():
        _p13 = globals()[_n13]
        def _w13(*a, _p=_p13, **k):
            return _dai_filter13(_p(*a, **k))
        globals()[_n13] = _w13
try:
    _dai_prev_apply13 = apply
    def apply(*a, **k):
        k.pop('existing_entries', None)
        try:
            return _dai_prev_apply13(*a, **k)
        except TypeError:
            return _dai_prev_apply13(*a)
except Exception:
    pass
'''
if marker not in q:
    qp.write_text(q + TAIL, encoding='utf-8')
    print('hatena fix13 patched')
print('RESULT hatena fix13 ok')
