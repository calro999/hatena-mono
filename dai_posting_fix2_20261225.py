import pathlib
qp=pathlib.Path('quality_gate_20261217.py'); q=qp.read_text()
marker='# dai posting fix7 20261225'
if marker not in q:
    q+=chr(10)+marker+chr(10)+'''try:
    _dai_prev_amz_fix_fix7=_dai_amz_fix
    def _dai_amz_fix(h,name=''):
        try:
            h=_dai_prev_amz_fix_fix7(h,name)
        except TypeError:
            h=_dai_prev_amz_fix_fix7(h)
        label=chr(9654)+' Amazon'+chr(12391)+chr(12418)+chr(21516)+chr(12376)+chr(21830)+chr(21697)+chr(12434)+chr(25506)+chr(12377)
        plain='Amazon'+chr(12391)+chr(12418)+chr(21516)+chr(12376)+chr(21830)+chr(21697)+chr(12434)+chr(25506)+chr(12377)
        h=h.replace(label,'').replace(plain,'')
        import urllib.parse as _up
        url='https://www.amazon.co.jp/s?k='+_up.quote(str(name or 'item'))
        h=h+'<p><a href="'+url+'" target="_blank" rel="nofollow noopener sponsored" style="display:inline-block;background:#c0392b;color:#fff;padding:10px 18px;border-radius:6px;text-decoration:none;font-weight:bold;">'+label+'</a></p>'
        return h
except Exception:
    pass
'''
    qp.write_text(q)
    print('hatena fix7 patched')
print('RESULT hatena fix7 ok')
