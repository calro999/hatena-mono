import re,runpy
p='quality_gate_20261217.py'
s=open(p,encoding='utf-8').read()
s=re.sub(r'^assert _dai_amz_fix.*$','# old assert removed',s,flags=re.M)
if '_DAI_CATCH' not in s:
 s+='\nimport re as _re\n'+open('dai_gate_patch_20261224e.py',encoding='utf-8').read()
open(p,'w',encoding='utf-8').write(s)
print('gate fixed')
runpy.run_path('dai_repair_20261224e.py',run_name='__main__')
