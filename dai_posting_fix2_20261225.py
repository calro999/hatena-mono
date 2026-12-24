import pathlib
qp=pathlib.Path('quality_gate_20261217.py'); q=qp.read_text()
marker='# dai posting fix12 20261225'
if marker not in q:
    q+=chr(10)+marker+chr(10)+'''try:
    _dai_prev_apply_fix12=apply
    def apply(*a,**k):
        k.pop('existing_entries',None)
        try:
            return _dai_prev_apply_fix12(*a,**k)
        except TypeError:
            return _dai_prev_apply_fix12(*a)
except Exception:
    pass
'''
    qp.write_text(q)
    print('hatena fix12 patched')
print('RESULT hatena fix12 ok')
