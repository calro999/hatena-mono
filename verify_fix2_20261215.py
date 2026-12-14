# -*- coding: utf-8 -*-
import pathlib,re
ROOT=pathlib.Path('.')
changed=[]
def read(p):
 return (ROOT/p).read_text(encoding='utf-8') if (ROOT/p).exists() else ''
def write(p,s):
 if read(p)!=s:
  (ROOT/p).write_text(s,encoding='utf-8');changed.append(p);print('PATCHED',p)
s=read('quality_rules.py')
s=re.sub(r'_orig_validate_quality\s*=\s*validate_quality\b','_orig_validate_quality=_validate_quality_legacy',s)
s=re.sub(r'_orig_validate\s*=\s*validate_quality\b','_orig_validate=_validate_quality_legacy',s)
write('quality_rules.py',s)
s=read('daily_limit.py')
s=s.replace('data = {"date": today, "rakuten_main": 15, "amazon_search_sub": 0, "yahoo_draft": 5}','data = {"date": today, "rakuten_main": 0, "amazon_search_sub": 0, "yahoo_draft": 0}')
write('daily_limit.py',s)
s=read('rakuten_api.py')
s=re.sub(r'return self\._get_mock_items\([^)]*\)','return []',s)
write('rakuten_api.py',s)
s=read('article_generator.py')
for i,line in enumerate(s.splitlines(),1):
 if 140<=i<=260 and ('cta' in line or 'amazon_search' in line): print('DIAG cta',i,line.rstrip()[:200])
s=s.replace('cta_url=amazon_search_url if kind=="amazon" else affiliate_url','cta_url=affiliate_url')
s=s.replace('cta_label="Amazonでも同じ商品を探す" if kind=="amazon" else "楽天市場で価格と在庫を見る"','cta_label="楽天市場で価格と在庫を見る"')
s=s.replace('def cta(kind="rakuten"):\n        if not cta_url:','def cta(kind="rakuten"):\n        _url=amazon_search_url if kind=="amazon" else cta_url\n        _label="Amazonでも同じ商品を探す" if kind=="amazon" else cta_label\n        if not _url:')
s=s.replace('href="{cta_url}"','href="{_url}"').replace('>{cta_label}</a>','>{_label}</a>')
write('article_generator.py',s)
print('CHANGED',changed)
import py_compile
for f in ['quality_rules.py','daily_limit.py','rakuten_api.py','amazon_hatena_poster.py','article_generator.py','draft_poster.py','article_formatter.py','test_generate.py']:
 py_compile.compile(f,doraise=True);print('COMPILE OK',f)
from quality_rules import validate_quality
bad=validate_quality('使い心地を検証',"<p>0円</p><h2>よくある質問</h2><p>Q1. A1. Q2. A2. Q3. A3.</p>",['家電'])
print('GATE BAD CASE',bad);assert bad
import daily_limit;print('LIMITS',daily_limit.LIMITS)


s=read('draft_poster.py')
s=re.sub(r'placeholder = "[^"]*"','placeholder = "__YAHOO_AFFILIATE_URL__"',s)
s=s.replace('time.sleep(3)','time.sleep(POST_INTERVAL_SEC)')
s=s.replace('os.environ.get("NUM_DRAFTS", "3")','os.environ.get("NUM_DRAFTS", "5")')
if 'POST_INTERVAL_SEC' not in s.split('def main')[0]:
 s=s.replace('API_INTERVAL = 10','API_INTERVAL = 10\nPOST_INTERVAL_SEC = 600')
write('draft_poster.py',s);print('DRAFT_PATCH_DONE')

s=read('article_generator.py')
s=s.replace('if mode == "amazon" and not amazon_url:','if not amazon_url:')
_block=chr(10).join([
'        def cta(kind="rakuten"):',
'            _url = amazon_url if kind == "amazon" else (rakuten_url or cta_url)',
'            _label = "Amazonでも同じ商品を探す" if kind == "amazon" else cta_label',
'            if not _url:',
'                return ""',
'            return (\'<div style="text-align:center;margin:24px 0;">\'',
'                    f\'<a href="{esc(_url)}" target="_blank" rel="nofollow sponsored noopener" \'',
'                    f\'style="display:inline-block;background:#bf0000;color:#fff;padding:14px 32px;border-radius:8px;text-decoration:none;font-weight:bold;">{_label}</a></div>\')',
''])
_out=[];_skip=False
for _line in s.splitlines(True):
 if 'def cta(kind=' in _line:
  _skip=True;_out.append(_block);continue
 if _skip and _line.strip()=='parts = []':
  _skip=False;_out.append(_line);continue
 if not _skip:_out.append(_line)
s=''.join(_out)
write('article_generator.py',s)
print('CTA_PATCH_DONE')
s=read('article_generator.py')
s=s.replace('cta_url=affiliate_url','cta_url=product.get("url") or product.get("affiliateUrl") or ""')
write('article_generator.py',s)
print('CTA URL FIXED')




