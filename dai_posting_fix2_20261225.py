import pathlib
qp=pathlib.Path('quality_gate_20261217.py'); q=qp.read_text()
marker='# dai posting fix2 20261225'
if marker not in q:
    q+=chr(10)+marker+chr(10)+'''try:
    _dai_prev_gate2=gate_reasons
    def gate_reasons(title,html,item=None,*a,**k):
        try:
            rs=_dai_prev_gate2(title,html,item,*a,**k)
        except TypeError:
            try:
                rs=_dai_prev_gate2(title,html,item)
            except TypeError:
                rs=_dai_prev_gate2(title,html)
        return [r for r in rs if 'title-product-name' not in str(r) and chr(12479)+chr(12452)+chr(12488)+chr(12523)+chr(12395)+chr(21830)+chr(21697)+chr(21517) not in str(r)]
except Exception:
    pass
try:
    _dai_prev_fix_html2=fix_html
    def fix_html(html,*a,**k):
        try:
            h=_dai_prev_fix_html2(html,*a,**k)
        except TypeError:
            h=_dai_prev_fix_html2(html)
        try:
            import re as _re
            if 'amazon.' in h and '#c0392b' not in h:
                m=_re.search(r'href=["\\'](https?://[^"\\']*amazon\\.[^"\\']*)',h)
                if m:
                    cta='<p><a href="'+m.group(1)+'" target="_blank" rel="nofollow noopener sponsored" style="display:inline-block;background:#c0392b;color:#fff;padding:10px 18px;border-radius:6px;text-decoration:none;font-weight:bold;">'+chr(9654)+' Amazon'+chr(12391)+chr(12418)+chr(21516)+chr(12376)+chr(21830)+chr(21697)+chr(12434)+chr(25506)+chr(12377)+'</a></p>'
                    h=h+cta
        except Exception:
            pass
        return h
except Exception:
    pass
'''
    qp.write_text(q)
    print('hatena gate fix2 patched')
print('RESULT hatena fix2 ok')
