# -*- coding: utf-8 -*-
"""Stop scheduled Hatena Yahoo-main entries by entry id (Atom feed excludes scheduled)."""
import os, re, time, base64, hashlib, datetime, requests
import xml.etree.ElementTree as ET
HID = os.environ['HATENA_ID']; KEY = os.environ['HATENA_API_KEY']
BLOG = os.environ.get('HATENA_BLOG_DOMAIN') or 'mono-repo.hatenablog.jp'
NS = {'atom': 'http://www.w3.org/2005/Atom', 'app': 'http://www.w3.org/2007/app'}
ET.register_namespace('', NS['atom']); ET.register_namespace('app', NS['app'])
ENTRY_IDS = ['14729835035354128479','14729835035355538463','14729835035355539710','14729835035355546269','14729835035355546998','14729835035355547172','14729835035355547819','14729835035355548714','14729835035355549401']
def wsse():
    nonce = os.urandom(16); created = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    digest = base64.b64encode(hashlib.sha1(nonce + created.encode() + KEY.encode()).digest()).decode()
    return {'X-WSSE': f'UsernameToken Username="{HID}", PasswordDigest="{digest}", Nonce="{base64.b64encode(nonce).decode()}", Created="{created}"', 'Content-Type': 'application/atom+xml; charset=utf-8'}
def txt(e, p):
    x = e.find(p, NS); return (x.text or '') if x is not None else ''
def main():
    stopped = 0
    for eid in ENTRY_IDS:
        url = f'https://blog.hatena.ne.jp/{HID}/{BLOG}/atom/entry/{eid}'
        r = requests.get(url, headers=wsse(), timeout=30)
        print('GET', eid, r.status_code)
        if r.status_code != 200:
            print(r.text[:300]); continue
        e = ET.fromstring(r.content)
        title = txt(e, 'atom:title'); published = txt(e, 'atom:published')
        control = e.find('app:control', NS)
        if control is None: control = ET.SubElement(e, f"{{{NS['app']}}}control")
        d = control.find('app:draft', NS)
        if d is None: d = ET.SubElement(control, f"{{{NS['app']}}}draft")
        d.text = 'yes'
        # move published to past so draft is not treated as scheduled
        pub = e.find('atom:published', NS)
        if pub is not None: pub.text = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        xml = ET.tostring(e, encoding='utf-8', xml_declaration=True)
        r2 = requests.put(url, headers=wsse(), data=xml, timeout=30)
        print('STOP->DRAFT', r2.status_code, published, title[:70])
        if r2.status_code in (200, 201): stopped += 1
        else: print(r2.text[:500])
        time.sleep(1)
    print(f'STOPPED_SCHEDULED={stopped}/{len(ENTRY_IDS)}')

# dai title gate all flows 20261227 (comparison etc; reservation/travel excluded)
try:
    import os as _dai_os, sys as _dai_sys
    _dai_sys.path.insert(0, _dai_os.path.dirname(_dai_os.path.abspath(__file__)) or '.')
    _dai_sys.path.insert(0, _dai_os.getcwd())
    import title_seo_20261227 as _dai_ts_all
    _dai_ts_all.install(globals())
except Exception:
    pass

if __name__ == '__main__': main()
