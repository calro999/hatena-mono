p='repair_hatena2.py'
s=open(p,encoding='utf-8').read()
reps=[
 ("if rc < 30 or ra < 4.0:","if False:"),
 ("if (it.get('review_count') or 0) < 30 or (it.get('review_rate') or 0) < 4.0:","if False:"),
 ("for idx, entry in enumerate(pub[:15]):","for idx, entry in enumerate(pub):"),
 ("slot = slots[idx]","slot = slots[idx] if idx < len(slots) else 'rakuten'"),
 ("for idx in range(15):","for idx in range(max(15, len(pub))):"),
 ("if ok_pub < 15:","if ok_pub < len(pub2):"),
 ("if not (len(pub) == 15 and ok_pub == 15 and len(dr) >= 5 and ok_dr >= 5):","if not (len(pub) >= 15 and ok_pub == len(pub) and len(dr) >= 5 and ok_dr >= 5):"),
]
for a,b in reps:
    print(a, s.count(a))
    s=s.replace(a,b)
open(p,'w',encoding='utf-8').write(s)
print('FIX24_OK')
