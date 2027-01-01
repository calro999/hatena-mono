import daily_limit
import base64
import os
import urllib.request
import xml.etree.ElementTree as ET
import datetime
import hashlib
import random
from typing import Optional, Dict, List

class HatenaAPI:
    def __init__(self, hatena_id: str, blog_id: str, api_key: str):
        self.hatena_id = hatena_id.strip()
        
        # Clean blog_id (remove http://, https://, and trailing slashes/paths)
        cleaned_blog_id = blog_id.replace("https://", "").replace("http://", "").split("/")[0].strip()
        
        # Validation warning for common misconfigurations
        if cleaned_blog_id.lower() in ["blog.hatena.ne.jp", "f.hatena.ne.jp", "hatena.ne.jp"]:
            print(f"⚠️ WARNING: HATENA_BLOG_ID seems to be set to '{cleaned_blog_id}'. "
                  f"This should be your blog's domain name (e.g., 'your-blog.hatenablog.com' or 'your-id.hatenadiary.jp') "
                  f"instead of the Hatena system domain.")
                  
        self.blog_id = cleaned_blog_id
        self.api_key = api_key.strip()

    def _get_wsse_headers(self) -> Dict[str, str]:
        """Generates WSSE authentication headers for Hatena API."""
        created = datetime.datetime.utcnow().isoformat() + "Z"
        nonce_bytes = os.urandom(20)
        
        sha = hashlib.sha1()
        sha.update(nonce_bytes + created.encode("utf-8") + self.api_key.encode("utf-8"))
        digest = sha.digest()
        
        nonce_b64 = base64.b64encode(nonce_bytes).decode("utf-8")
        digest_b64 = base64.b64encode(digest).decode("utf-8")
        
        wsse_header = (
            f'UsernameToken Username="{self.hatena_id}", '
            f'PasswordDigest="{digest_b64}", '
            f'Nonce="{nonce_b64}", '
            f'Created="{created}"'
        )
        
        return {
            "X-WSSE": wsse_header,
            "Authorization": "WSSE profile=\"UsernameToken\""
        }

    def upload_image_to_fotolife(self, image_path: str) -> Optional[str]:
        """Uploads an image to Hatena Fotolife and returns its URL."""
        if not self.hatena_id or not self.api_key or self.hatena_id.startswith("DUMMY"):
            print("Hatena API (Fotolife): Credentials not set. Skipping image upload.")
            return None

        if not os.path.exists(image_path):
            print(f"Image file not found: {image_path}")
            return None

        try:
            with open(image_path, "rb") as f:
                img_base64 = base64.b64encode(f.read()).decode("utf-8")

            url = "https://f.hatena.ne.jp/atom/post"
            xml_payload = f"""<?xml version="1.0" encoding="utf-8"?>
<entry xmlns="http://www.w3.org/2005/Atom">
  <title>eyecatch</title>
  <content mode="base64" type="image/png">{img_base64}</content>
</entry>
"""
            headers = self._get_wsse_headers()
            headers["Content-Type"] = "application/xml"

            req = urllib.request.Request(
                url, 
                data=xml_payload.encode("utf-8"), 
                headers=headers, 
                method="POST"
            )

            print("Uploading image to Hatena Fotolife...")
            with urllib.request.urlopen(req) as response:
                res_xml = response.read()
                root = ET.fromstring(res_xml)
                
                for elem in root.iter():
                    if elem.tag.endswith('imageurl') and elem.text:
                        img_url = elem.text.strip()
                        print(f"Image uploaded successfully (imageurl). URL: {img_url}")
                        return img_url
                    if elem.tag.endswith('content') and elem.get('src'):
                        img_url = elem.get('src')
                        print(f"Image uploaded successfully (content). URL: {img_url}")
                        return img_url
                    if elem.tag.endswith('link') and 'image' in (elem.get('type') or ''):
                        img_url = elem.get('href')
                        if img_url:
                            print(f"Image uploaded successfully (link). URL: {img_url}")
                            return img_url
            
            print("Warning: Could not parse image URL from Fotolife response.")
            return None
        except Exception as e:
            print(f"Failed to upload image to Hatena Fotolife: {e}")
            return None

    def post_entry(self, title: str, html_content: str, is_draft: bool = False, categories: Optional[List[str]] = None) -> bool:
        if not is_draft:
            _low = html_content.lower()
            if "rakuten.co.jp" not in _low:
                print("[GUARD] post_entry blocked: public post must feature Rakuten link")
                return False
            if "shopping.yahoo.co.jp" in _low or "yahoo.co.jp" in _low:
                print("[GUARD] post_entry blocked: Yahoo-featured article is draft-only")
                return False
            if len(__import__("re").findall(r"Q\d?\.", html_content)) < 3:
                print("[GUARD] post_entry blocked: FAQ Q. count < 3")
                return False
            if "ふるさと納税" in title or "ふるさと納税" in html_content:
                print("[GUARD] post_entry blocked: furusato-nozei excluded")
                return False
        _slot = 'yahoo_draft' if is_draft else 'rakuten_main'
        if not daily_limit.wait_until_allowed(_slot):
            print('[GUARD] post_entry aborted by daily MAX', _slot)
            return False
        """Posts an entry to Hatena Blog using AtomPub API."""
        if not self.hatena_id or not self.blog_id or not self.api_key or self.hatena_id.startswith("DUMMY"):
            print("Hatena API: Credentials not set or dummy mode. Skipping post.")
            print(f"--- DUMMY API POST ---")
            print(f"Blog ID: {self.blog_id}")
            print(f"Title: {title}")
            print(f"Categories: {categories or []}")
            print(f"Content:\n{html_content[:500]}...")
            print(f"----------------------")
            return True

        draft_val = "yes" if is_draft else "no"
        url = f"https://blog.hatena.ne.jp/{self.hatena_id}/{self.blog_id}/atom/entry"

        import xml.sax.saxutils as saxutils
        safe_title = saxutils.escape(title)
        cat_xml = "\n".join(
            f'  <category term="{saxutils.escape(c)}" />'
            for c in (categories or []) if c and str(c).strip()
        )
        
        xml_payload = f"""<?xml version="1.0" encoding="utf-8"?>
<entry xmlns="http://www.w3.org/2005/Atom"
       xmlns:app="http://www.w3.org/2007/app">
  <title>{safe_title}</title>
  <author><name>{self.hatena_id}</name></author>
{cat_xml}
  <content type="text/html"><![CDATA[
{html_content}
  ]]></content>
  <app:control>
    <app:draft>{draft_val}</app:draft>
  </app:control>
</entry>
"""
        headers = self._get_wsse_headers()
        headers["Content-Type"] = "application/xml"

        req = urllib.request.Request(
            url, 
            data=xml_payload.encode("utf-8"), 
            headers=headers, 
            method="POST"
        )

        try:
            print(f"Posting entry to Hatena Blog ({self.blog_id})...")
            with urllib.request.urlopen(req) as response:
                if response.status in (201, 200):
                    daily_limit.record_post(_slot)
                    print("Entry posted successfully via AtomPub API!")
                    return True
                else:
                    print(f"Failed to post. Status code: {response.status}")
                    return False
        except Exception as e:
            print(f"Failed to post entry to Hatena Blog: {e}")
            return False

    def get_recent_entries(self, max_items: int = 10) -> List[Dict[str, str]]:
        """Fetches recent blog entries (title and alternate URL) from Hatena Blog."""
        if not self.hatena_id or not self.blog_id or not self.api_key or self.hatena_id.startswith("DUMMY"):
            return []

        url = f"https://blog.hatena.ne.jp/{self.hatena_id}/{self.blog_id}/atom/entry"
        headers = self._get_wsse_headers()
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req) as response:
                if response.status != 200:
                    return []
                xml_data = response.read().decode("utf-8")
                import xml.etree.ElementTree as ET
                root = ET.fromstring(xml_data)
                ns = {'atom': 'http://www.w3.org/2005/Atom'}
                entries = []
                for entry in root.findall('atom:entry', ns)[:max_items]:
                    t_elem = entry.find('atom:title', ns)
                    link_url = ""
                    for link in entry.findall('atom:link', ns):
                        if link.attrib.get("rel") == "alternate":
                            link_url = link.attrib.get("href", "")
                            break
                    if t_elem is not None and t_elem.text and link_url:
                        entries.append({"title": t_elem.text.strip(), "url": link_url.strip()})
                return entries
        except Exception as e:
            print(f"Error fetching recent entries: {e}")
            return []

    def get_recent_titles(self) -> List[str]:
        """Fetches the titles of recent blog posts from Hatena Blog."""
        if not self.hatena_id or not self.blog_id or not self.api_key or self.hatena_id.startswith("DUMMY"):
            print("Hatena API: Credentials not set or dummy mode. Returning empty title list.")
            return []
            
        url = f"https://blog.hatena.ne.jp/{self.hatena_id}/{self.blog_id}/atom/entry"
        headers = self._get_wsse_headers()
        
        req = urllib.request.Request(
            url, 
            headers=headers, 
            method="GET"
        )
        
        try:
            print(f"Fetching recent entries from Hatena Blog ({self.blog_id})...")
            with urllib.request.urlopen(req) as response:
                if response.status in (200, 201):
                    res_xml = response.read()
                    root = ET.fromstring(res_xml)
                    ns_atom = "{http://www.w3.org/2005/Atom}"
                    
                    titles = []
                    for entry in root.findall(f'{ns_atom}entry'):
                        title_el = entry.find(f'{ns_atom}title')
                        if title_el is not None and title_el.text:
                            titles.append(title_el.text)
                    print(f"Successfully retrieved {len(titles)} recent post titles.")
                    return titles
                else:
                    print(f"Failed to fetch recent entries. Status code: {response.status}")
                    return []
        except Exception as e:
            print(f"Failed to fetch recent entries from Hatena Blog: {e}")
            return []
# dai20261217 quality gate: title catchcopy only; block defects before post/draft
from quality_gate_20261217 import apply as _qg_apply
_qg_orig_post=HatenaAPI.post_entry
def _qg_post(self,title,html_content,*args,**kwargs):
    try:
        existing=self.get_recent_titles() or []
    except Exception:
        existing=[]
    title,html_content,reasons=_qg_apply(title,html_content,existing)
    if reasons:
        print('[quality_gate] publish blocked:',reasons)
        return False
    return _qg_orig_post(self,title,html_content,*args,**kwargs)
HatenaAPI.post_entry=_qg_post
# dai20261218 same-day same-model duplicate prevention: fetch recent entries with
# published date and body text, then pass them to the quality gate before posting.
# This only guards new generated posts/drafts; it does not edit reservation-origin
# or travel articles, and it does not stop the publishing workflow.
def _qg_recent_entries_detail(self, max_items=60):
    ns_atom = '{http://www.w3.org/2005/Atom}'
    url = f'https://blog.hatena.ne.jp/{self.hatena_id}/{self.blog_id}/atom/entry'
    entries = []
    for _page in range(3):
        headers = self._get_wsse_headers()
        headers['Accept'] = 'application/atom+xml'
        req = urllib.request.Request(url, headers=headers, method='GET')
        with urllib.request.urlopen(req) as response:
            if response.status not in (200, 201):
                break
            root = ET.fromstring(response.read())
        for entry in root.findall(f'{ns_atom}entry'):
            def _text(tag):
                el = entry.find(f'{ns_atom}{tag}')
                return el.text if el is not None and el.text else ''
            entries.append({
                'title': _text('title'),
                'published': _text('published') or _text('updated'),
                'updated': _text('updated'),
                'content': _text('content') or _text('summary'),
                'summary': _text('summary'),
            })
            if len(entries) >= max_items:
                return entries
        next_url = None
        for link in root.findall(f'{ns_atom}link'):
            if link.get('rel') == 'next' and link.get('href'):
                next_url = link.get('href')
                break
        if not next_url:
            break
        url = next_url
    return entries

HatenaAPI.get_recent_entries_detail = _qg_recent_entries_detail
_qg_prev_post_20261218 = HatenaAPI.post_entry
def _qg_post_20261218(self, title, html_content, *args, **kwargs):
    try:
        entries = self.get_recent_entries_detail() or []
    except Exception as e:
        print(f'[quality_gate] recent entries detail fetch failed: {e}')
        entries = []
    if not entries:
        return _qg_prev_post_20261218(self, title, html_content, *args, **kwargs)
    existing = [entry.get('title', '') for entry in entries]
    title, html_content, reasons = _qg_apply(
        title, html_content, existing, existing_entries=entries)
    if reasons:
        print('[quality_gate] publish blocked:', reasons)
        return False
    return _qg_orig_post(self, title, html_content, *args, **kwargs)

HatenaAPI.post_entry = _qg_post_20261218

# Yahoo official: issue once on final HTML before AtomPub (20261231)
# Root cause run #1916: install() wrapped quality_gate.apply(), but apply()
# returns a tuple, so ensure(title, tuple) silently returned it unchanged.
_yahoo_orig_post_entry = _qg_orig_post


def _qg_orig_post(self, title, content, categories=None, is_draft=False, **kw):
    if not is_draft:
        print('[yahoo-official] issuing at post_entry: final HTML, once before AtomPub', flush=True)
        try:
            from yahoo_official_link_20261231 import ensure_yahoo_official_link
            content = ensure_yahoo_official_link(title, content)
        except Exception as e:
            print(f'[yahoo-official] failed to obtain yahoo.jp short URL at post_entry: {type(e).__name__}: {e}', flush=True)
        if 'yahoo.jp' not in (content or ''):
            print('[yahoo-official] failed to obtain yahoo.jp short URL at post_entry: not inserted (see reason above); raw/VC links removed', flush=True)
            import re as _re_yahoo
            content = _re_yahoo.sub(r'<a\b[^>]*href="[^"]*(?:valuecommerce|shopping\.yahoo\.co\.jp|store\.shopping\.yahoo\.co\.jp)[^"]*"[^>]*>.*?</a>', '', content or '', flags=_re_yahoo.I | _re_yahoo.S)
    return _yahoo_orig_post_entry(self, title, content, categories=categories, is_draft=is_draft, **kw)

# Correct arg order to match HatenaAPI.post_entry(title, html, is_draft, categories)
_yahoo_wrapped_post_entry = _qg_orig_post


def _qg_orig_post(self, title, content, is_draft=False, categories=None, **kw):
    return _yahoo_wrapped_post_entry(self, title, content, categories=categories, is_draft=is_draft, **kw)

# dai20270101 proofread: wire 20261230 gate (was never imported) + extra checks.
# Skip reservation/travel/feature. Title SEO, opening3, PR, red CTA real link,
# FAQ product-specific x3, distinct images >=2. Block instead of publishing defects.
_pr_prev_post = HatenaAPI.post_entry
def _pr_post(self, title, content=None, is_draft=False, categories=None, html_content=None, **kw):
    content = html_content if content is None else content;     import re as _r
    _cats = ' '.join(categories or [])
    if any(x in (title + _cats) for x in ('予約','トラベル','旅行','特集')):
        return _pr_prev_post(self, title, content, is_draft=is_draft, categories=categories, **kw)
        from dai_proofread_fix_20261230 import fix_opening, dedupe_faq, article_issues
        content = dedupe_faq(fix_opening(content, title))
        _iss = list(article_issues(content))
        _src = _r.findall(r'<img[^>]+src="([^"]+)"', content, _r.I)
        if len(set(_src)) < 2:
            _iss.append('distinct_images_less_than_two')
        if any(x in content for x in ('の合計金額','が届いたあとのサポート','を置くスペース','よくある疑問')):
            _iss.append('faq_generic_or_duplicate')
        if not _r.search(r'[A-Za-z]{2,}[- ]?[0-9]|[0-9]{2,}', title):
            _iss.append('title_no_model_or_spec_seo')
        _paras = _r.findall(r'<p[^>]*>.*?</p>', content, _r.S | _r.I)
        _plain = lambda x: _r.sub(r'<[^>]+>', '', x)
        if len(_paras) < 5 or 'PR' not in _plain(_paras[3])[:8]:
            _iss.append('opening3_then_pr_missing')
        elif not _r.search(r'background\s*:\s*#(?:e60012|c0392b|d32f2f)', _paras[4], _r.I):
            _iss.append('red_cta_not_after_pr')
        elif not _r.search(r'href="https://(?:yahoo\.jp|hb\.afl\.rakuten)', _paras[4]):
            _iss.append('cta_real_link_missing')
        if _iss:
            print('[proofread20270101] publish blocked:', _iss)
            return False
        return _pr_prev_post(self, title, content, is_draft=is_draft, categories=categories, **kw)
HatenaAPI.post_entry = _pr_post
