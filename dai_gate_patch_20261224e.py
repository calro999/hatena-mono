# dai20261224e: Amazon CTA自己削除・汎用リード・タイトル不一致・量/画像/見出しゲート
def _dai_amz_fix(h):
 h=h or ''
 m=_re.search(r'amazon\.co\.jp/s\?k=([^"&\s]+)',h)
 if not m: return h
 cta='<p style="text-align:center;margin:16px 0;"><a href="https://www.amazon.co.jp/s?k='+m.group(1)+'" target="_blank" rel="nofollow sponsored noopener" style="display:inline-block;background:#ff9900;color:#111;font-weight:bold;padding:12px 28px;border-radius:8px;text-decoration:none;">▶ Amazonでも同じ商品を探す</a></p>'
 pat=_re.compile(r'(?:<p[^>]*>\s*)?<a[^>]*href="[^"]*amazon\.co\.jp[^"]*"[^>]*>[^<]*Amazonでも同じ商品を探す[^<]*</a>(?:\s*</p>)?')
 seen=[0]
 def _repl(mo):
  seen[0]+=1
  return cta if seen[0]==1 else ''
 h=pat.sub(_repl,h)
 if seen[0]==0: h=_re.sub(r'▶?\s*Amazonでも同じ商品を探す',lambda mo:cta,h,count=1)
 return h
assert _dai_amz_fix('<p><a href="https://www.amazon.co.jp/s?k=x">Amazonでも同じ商品を探す</a></p>').count('Amazonでも同じ商品を探す')==1
_dai_prev_apply_e=apply
def _dai_alt_name(h):
 m=_re.search(r'<img[^>]+alt="([^"]{4,120})"',h or '')
 n=_plain(m.group(1)) if m else ''
 return _re.sub(r'\s+',' ',_re.sub(r'【[^】]*】','',n)).strip()[:60]
_DAI_CATCH=[('炊飯器','土鍋のような甘みで、毎日のごはんが楽しみになる'),('圧力鍋','ほったらかしで味がしみる、忙しい日の夕食が軽くなる'),('加湿器','乾燥する夜も、部屋の空気がほっと潤う'),('空気清浄機','部屋の空気が澄んで、深呼吸したくなる'),('掃除機','掃除の手間が減って、床がすっきり気持ちいい'),('湯たんぽ','布団に入った瞬間から、朝までぬくぬく'),('防災','いざという時の備えが、玄関でそっと待ってくれる'),('給餌器','留守中もペットのごはんと様子が見えて安心'),('スーツケース','預けずに機内へ、移動が軽くなって旅が楽になる'),('電熱ベスト','アウターの下で温まって、冬の外出がつらくない')]
def apply(title,html,existing=None,item=None):
 t,h,reasons=_dai_prev_apply_e(title,html,existing,item)
 reasons=list(reasons or []);h=_dai_amz_fix(h)
 name=str(item.get('itemName') or item.get('name') or item.get('title') or '').strip() if isinstance(item,dict) else ''
 if not name: name=_dai_alt_name(h)
 if name and 'この商品' in _plain(h)[:400]: h=h[:3000].replace('「この商品」','「'+name+'」').replace('この商品',name)+h[3000:]
 prod=name+' '+_plain(h)[:1500]
 try: tt=_topics_20261224(t);pt=_topics_20261224(prod)
 except Exception: tt=set();pt=set()
 if tt and pt and not (tt & pt): t=next((c for k,c in _DAI_CATCH if k in prod),(name[:28]+'で、毎日の不便が軽くなる') if name else t)
 body=_plain(h)
 if len(body)<2300: reasons.append('dai20261224e:本文約2500字未満('+str(len(body))+'字)')
 if len(set(_re.findall(r'<img[^>]+src="([^"]+)"',h)))<2: reasons.append('dai20261224e:異なる画像2種未満')
 if len(_re.findall(r'<h[23][ >]',h))<8: reasons.append('dai20261224e:小見出し不足')
 if 'この商品' in body[:400]: reasons.append('dai20261224e:冒頭が汎用表現')
 return t,h,reasons
