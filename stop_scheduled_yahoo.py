# -*- coding: utf-8 -*-
"""Stop scheduled Hatena entries that would publish Yahoo-main / no-FAQ.
Scheduled entries bypass the daily limit and the publish gate, so any future
entry whose first shop link is Yahoo (or that lacks FAQ x3) is set to draft.
Also reports draft counts (Yahoo drafts created today).
"""
import os, re, time, base64, hashlib, datetime, requests
import xml.etree.ElementTree as ET

HID = os.environ['HATENA_ID']; KEY = os.environ['HATENA_API_KEY']
BLOG = os.environ.get('HATENA_BLOG_DOMAIN') or os.environ.get('HATENA_BLOG_DOMAIN') or 'mono-repo.hatenablog.jp'
NS = {'atom': 'http://www.w3.org/2005/Atom', 'app': 'http://www.w3.org/2007/app'}
ET.register_namespace('', NS['atom']); ET.register_namespace('app', NS['app'])
JST = datetime.timezone(datetime.timedelta(hours=9))

def wsse():
    nonce = os.urandom(16); created = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    digest = base64.b64encode(hashlib.sha1(nonce + created.encode() + KEY.encode()).digest()).decode()
    return {'X-WSSE': f'UsernameToken Username="{HID}", PasswordDigest="{digest}", Nonce="{base64.b64encode(nonce).decode()}", Created="{created}"', 'Content-Type': 'application/atom+xml; charset=utf-8'}

def fetch_all():
    entries = []; page = f'https://blog.hatena.ne.jp/{HID}/{BLOG}/atom/entry'
    for _ in range(12):
        r = requests.get(page, headers=wsse(), timeout=30)
        print('GET', page, r.status_code)
        if r.status_code != 200:
            print(r.text[:500]); break
        root = ET.fromstring(r.content)
        entries += root.findall('atom:entry', NS)
        nxt = [l.get('href') for l in root.findall('atom:link', NS) if l.get('rel') == 'next']
        if not nxt:
            break
        page = nxt[0]; time.sleep(1)
    return entries

def txt(e, path):
    x = e.find(path, NS)
    return (x.text or '') if x is not None else ''

def main():
    now = datetime.datetime.now(JST); today = now.strftime('%Y-%m-%d')
    stopped = 0; drafts = 0; yahoo_drafts_today = 0; scheduled_kept = 0
    for e in fetch_all():
        title = txt(e, 'atom:title'); content = txt(e, 'atom:content')
        published = txt(e, 'atom:published'); updated = txt(e, 'atom:updated')
        draft = txt(e, 'app:control/app:draft').strip().lower() == 'yes'
        edit = [l.get('href') for l in e.findall('atom:link', NS) if l.get('rel') == 'edit']
        yahoo_first = False
        yi = min([i for i in [content.find('shopping.yahoo'), content.find('Yahoo!ショッピングで見る')] if i >= 0], default=-1)
        ri = min([i for i in [content.find('hb.afl.rakuten'), content.find('item.rakuten'), content.find('楽天市場で見る')] if i >= 0], default=-1)
        if yi >= 0 and (ri < 0 or yi < ri):
            yahoo_first = True
        faq = len(re.findall(r'Q[\.．]', content))
        if draft:
            drafts += 1
            if updated[:10] == today and (yahoo_first or 'shopping.yahoo' in content):
                yahoo_drafts_today += 1
            continue
        try:
            pub_dt = datetime.datetime.fromisoformat(published.replace('Z', '+00:00')).astimezone(JST)
        except Exception:
            continue
        if pub_dt <= now:
            continue
        if not (yahoo_first or faq != 3):
            scheduled_kept += 1; print('KEEP scheduled', published, title[:60]); continue
        if not edit:
            print('NO_EDIT_LINK', title[:60]); continue
        control = e.find('app:control', NS)
        if control is None:
            control = ET.SubElement(e, f"{{{NS['app']}}}control")
        d = control.find('app:draft', NS)
        if d is None:
            d = ET.SubElement(control, f"{{{NS['app']}}}draft")
        d.text = 'yes'
        xml = ET.tostring(e, encoding='utf-8', xml_declaration=True)
        r = requests.put(edit[0], headers=wsse(), data=xml, timeout=30)
        print('STOP->DRAFT', r.status_code, published, 'yahoo_first=', yahoo_first, 'faq=', faq, title[:70])
        if r.status_code in (200, 201):
            stopped += 1
        else:
            print(r.text[:500])
        time.sleep(1)
    print(f'STOPPED_SCHEDULED={stopped} SCHEDULED_KEPT={scheduled_kept} DRAFT_TOTAL_SEEN={drafts} YAHOO_DRAFTS_TODAY_SEEN={yahoo_drafts_today}')

if __name__ == '__main__':
    main()
