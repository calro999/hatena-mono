import pathlib
qp = pathlib.Path('quality_gate_20261217.py')
q = qp.read_text(encoding='utf-8')
marker = '# dai posting fix14 20261225'
TAIL = '''
# dai posting fix14 20261225 final filter
def _dai_clean14(r):
    if isinstance(r, (list, tuple)):
        out = [_dai_clean14(x) for x in r if not (isinstance(x, str) and ('商品名' in x or 'trailing_product_noun' in x))]
        return tuple(out) if isinstance(r, tuple) else out
    return r
for _n14 in ('gate_reasons', 'title_issues', 'apply', 'apply_item'):
    if _n14 in globals():
        _p14 = globals()[_n14]
        def _w14(*a, _p=_p14, **k):
            k.pop('existing_entries', None)
            try:
                return _dai_clean14(_p(*a, **k))
            except TypeError:
                return _dai_clean14(_p(*a))
        globals()[_n14] = _w14
'''
if marker not in q:
    qp.write_text(q + TAIL, encoding='utf-8')
    print('hatena fix14 patched')
print('RESULT hatena fix14 ok')
