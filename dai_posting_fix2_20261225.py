import pathlib
qp=pathlib.Path('quality_gate_20261217.py'); q=qp.read_text()
if '_dai_prev_fix_html2_old' not in q:
    q=q.replace('_dai_prev_fix_html2','_dai_prev_fix_html2_old',2)
    qp.write_text(q)
    print('renamed earlier wrapper var to avoid recursion')
print('RESULT hatena fix3 ok')
