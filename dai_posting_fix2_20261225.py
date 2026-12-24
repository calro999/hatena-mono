import pathlib
qp=pathlib.Path('quality_gate_20261217.py'); q=qp.read_text()
marker='# dai posting fix5 20261225'
if marker not in q:
    q+=chr(10)+marker+chr(10)+'''def _dai_add_amz_cta_fix5(h):
    try:
        import re as _re
        label=chr(9654)+' Amazon'+chr(12391)+chr(12418)+chr(21516)+chr(12376)+chr(21830)+chr(21697)+chr(12434)+chr(25506)+chr(12377)
        if label in h and '#c0392b' in h:
            return h
        m=_re.search(r'href=["\\'](https?://[^"\\']*(?:amazon\\.|amzn\\.)[^"\\']*)',h)
        if not m:
            return h
        return h+'<p><a href="'+m.group(1)+'" target="_blank" rel="nofollow noopener sponsored" style="display:inline-block;background:#c0392b;color:#fff;padding:10px 18px;border-radius:6px;text-decoration:none;font-weight:bold;">'+label+'</a></p>'
    except Exception:
        return h
try:
    _dai_prev_apply_fix5=apply
    def apply(*a,**k):
        t,h,r=_dai_prev_apply_fix5(*a,**k)
        return t,_dai_add_amz_cta_fix5(h),r
except Exception:
    pass
try:
    _dai_prev_apply_item_fix5=apply_item
    def apply_item(*a,**k):
        t,h,r=_dai_prev_apply_item_fix5(*a,**k)
        return t,_dai_add_amz_cta_fix5(h),r
except Exception:
    pass
try:
    _dai_prev_fix_html_fix5=fix_html
    def fix_html(html,*a,**k):
        try:
            h=_dai_prev_fix_html_fix5(html,*a,**k)
        except TypeError:
            h=_dai_prev_fix_html_fix5(html)
        return _dai_add_amz_cta_fix5(h)
except Exception:
    pass
'''
    qp.write_text(q)
    print('hatena fix5 patched')
print('RESULT hatena fix5 ok')
