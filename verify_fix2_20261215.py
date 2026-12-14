# -*- coding: utf-8 -*-
import pathlib,re
ROOT=pathlib.Path('.')
changed=[]
def read(p):
 return (ROOT/p).read_text(encoding='utf-8') if (ROOT/p).exists() else ''
def write(p,s):
 if read(p)!=s:
  (ROOT/p).write_text(s,encoding='utf-8');changed.append(p);print('PATCHED',p)
# quality_rules参照（空白なし表記含む）
s=read('quality_rules.py')
s=re.sub(r'_orig_validate_quality\s*=\s*validate_quality\b','_orig_validate_quality=_validate_quality_legacy',s)
s=re.sub(r'_orig_validate\s*=\s*validate_quality\b','_orig_validate=_validate_quality_legacy',s)
write('quality_rules.py',s)
# daily_limit 実表記に合わせて15/0/5
s=read('daily_limit.py')
for i,line in enumerate(s.splitlines(),1):
 if re.search(r'rakuten_main|amazon_search_sub|yahoo_draft|LIMIT',line): print('DIAG daily',i,line.strip()[:160])
s=re.sub(r'([\'\"]rakuten_main[\'\"]\s*:\s*)\d+',r'\g<1>15',s)
s=re.sub(r'([\'\"]amazon_search_sub[\'\"]\s*:\s*)\d+',r'\g<1>0',s)
s=re.sub(r'([\'\"]yahoo_draft[\'\"]\s*:\s*)\d+',r'\g<1>5',s)
write('daily_limit.py',s)
# モック商品廃止
s=read('rakuten_api.py')
s=re.sub(r'return self\._get_mock_items\([^)]*\)','return []',s)
s=re.sub(r'return self\._mock_items\([^)]*\)','return []',s)
write('rakuten_api.py',s)
# 画像フォールバック生成をやめ、楽天画像が使えない候補はスキップ方向へ（診断のみ・生成呼び出し無効化）
s=read('amazon_hatena_poster.py')
for i,line in enumerate(s.splitlines(),1):
 if 210<=i<=245: print('DIAG img',i,line.rstrip()[:180])
write('amazon_hatena_poster.py',s)
print('CHANGED',changed)
import py_compile
for f in ['quality_rules.py','daily_limit.py','rakuten_api.py','amazon_hatena_poster.py','article_generator.py','draft_poster.py','article_formatter.py','test_generate.py']:
 py_compile.compile(f,doraise=True);print('COMPILE OK',f)
import importlib
for m in ['quality_rules','article_generator','draft_poster','test_generate','daily_limit']:
 importlib.import_module(m);print('IMPORT OK',m)
from quality_rules import validate_quality
bad=validate_quality('使い心地を検証',"<p>0円</p><h2>よくある質問</h2><p>Q1. A1. Q2. A2. Q3. A3.</p>",['家電'])
print('GATE BAD CASE',bad);assert bad
import daily_limit;print('LIMITS',getattr(daily_limit,'LIMITS',None))
