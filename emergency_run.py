# -*- coding: utf-8 -*-
"""Wrapper: scope emergency repair.
MODE=faq    -> only published 2026-12-14 articles with empty/missing FAQ (dai top priority)
MODE=repair -> pub14 all + only 2026-12-14 Yahoo drafts (future reserved drafts untouched)
MODE=verify -> same scope as repair
"""
import os
import emergency_20261215 as em
_orig_targets = em.targets
def scoped_targets(entries):
    pub14, drafts, pub13, future = _orig_targets(entries)
    if os.environ.get("MODE") == "faq":
        faq_pub = [e for e in pub14 if any(i.startswith("faq") for i in em.issues(e["title"], e["content"])[0])]
        print("FAQ_FIRST_TARGETS", [e["url"] for e in faq_pub])
        return faq_pub, [], pub13, []
    yahoo_drafts = [e for e in drafts if e["published"][:10] == "2026-12-14" and any("yahoo" in h for h in em.hrefs(e["content"]))]
    print("YAHOO_DRAFT_TARGETS", [(e["published"], e["title"]) for e in yahoo_drafts])
    return pub14, yahoo_drafts, pub13, []
em.targets = scoped_targets
if os.environ.get("MODE") == "faq":
    os.environ["MODE"] = "repair"
    em.MODE = "repair"
em.main()
