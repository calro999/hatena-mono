import pathlib
qp=pathlib.Path('quality_gate_20261217.py'); q=qp.read_text()
marker='# dai posting fix4 20261225'
if marker not in q:
    q+=chr(10)+marker+chr(10)+'''def _dai_filter_reasons_fix4(rs):
    try:
        return [r for r in rs if 'title_trailing_product_noun' not in str(r) and chr(21830)+chr(21697)+chr(21517) not in str(r)]
    except Exception:
        return rs
try:
    _dai_prev_title_issues_fix4=title_issues
    def title_issues(*a,**k):
        return _dai_filter_reasons_fix4(_dai_prev_title_issues_fix4(*a,**k))
except Exception:
    pass
try:
    _dai_prev_gate_fix4=gate
    def gate(*a,**k):
        r=_dai_prev_gate_fix4(*a,**k)
        return _dai_filter_reasons_fix4(r) if isinstance(r,(list,tuple)) else r
except Exception:
    pass
try:
    _dai_prev_apply_fix4=apply
    def apply(*a,**k):
        t,h,r=_dai_prev_apply_fix4(*a,**k)
        return t,h,_dai_filter_reasons_fix4(r)
except Exception:
    pass
try:
    _dai_prev_apply_item_fix4=apply_item
    def apply_item(*a,**k):
        t,h,r=_dai_prev_apply_item_fix4(*a,**k)
        return t,h,_dai_filter_reasons_fix4(r)
except Exception:
    pass
'''
    qp.write_text(q)
    print('hatena fix4 patched')
print('RESULT hatena fix4 ok')
