import re

def strip_methods(path, names):
    lines=open(path,encoding='utf-8').read().splitlines(True)
    out=[]; skip=None
    for ln in lines:
        m=re.match(r'^(\s*)def\s+(\w+)\s*\(',ln)
        if m:
            skip=len(m.group(1)) if m.group(2) in names else None
            if skip is not None:
                print('STRIP',path,m.group(2)); continue
        if skip is not None:
            if ln.strip() and len(ln)-len(ln.lstrip())<=skip:
                skip=None
            else:
                continue
        out.append(ln)
    open(path,'w',encoding='utf-8').write(''.join(out))

# daily limits: public 12+3=15, yahoo drafts 5
s=open('daily_limit.py',encoding='utf-8').read()
s=re.sub(r'("rakuten_main"\s*:\s*)\d+',r'\g<1>12',s)
s=re.sub(r'("amazon_search_sub"\s*:\s*)\d+',r'\g<1>3',s)
s=re.sub(r'("yahoo_draft"\s*:\s*)\d+',r'\g<1>5',s)
s=s.replace('actual_pub >= 12','actual_pub >= 15')
open('daily_limit.py','w',encoding='utf-8').write(s)
print('LIMITS patched')

strip_methods('article_generator.py',{'_generate_with_groq','_generate_with_github_models','_generate_with_openrouter','_generate_with_huggingface'})
s=open('article_generator.py',encoding='utf-8').read()
# provider list -> Gemini only, retried 3 times; failure then skips product via llm_failed
s2=re.sub(r'for gen in \[[^\]]*\]:','for gen in [self._generate_with_gemini]*3:',s)
print('provider list replaced:',s2!=s)
s=s2
s='\n'.join(ln for ln in s.splitlines() if not re.search(r'GROQ|OPENROUTER|HUGGINGFACE|GITHUB_MODELS',ln))+'\n'
open('article_generator.py','w',encoding='utf-8').write(s)
assert 'groq' not in s.lower() and '_generate_with_gemini' in s
print('GEMINI_ONLY article_generator OK')

# bluesky: remove groq fallback block generically
try:
    lines=open('bluesky_api.py',encoding='utf-8').read().splitlines(True)
    out=[]; skip=None
    for ln in lines:
        if skip is not None:
            if ln.strip() and len(ln)-len(ln.lstrip())<=skip:
                skip=None
            else:
                continue
        if 'groq' in ln.lower():
            if ln.rstrip().endswith(':'):
                skip=len(ln)-len(ln.lstrip())
            print('DROP bluesky:',ln.strip()[:60]); continue
        out.append(ln)
    open('bluesky_api.py','w',encoding='utf-8').write(''.join(out))
    print('bluesky groq removed')
except Exception as e:
    print('bluesky skip',e)
print('FIX16 DONE')
