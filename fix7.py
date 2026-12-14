# -*- coding: utf-8 -*-
"""repair_hatena2のHatenaAPI属性を実物に合わせる"""
path = "repair_hatena2.py"
src = open(path, encoding="utf-8").read()
src = src.replace("api.collection_url", "f'https://blog.hatena.ne.jp/{api.hatena_id}/{api.blog_id}/atom/entry'")
src = src.replace("api._get_headers()", "api._get_wsse_headers()")
open(path, "w", encoding="utf-8").write(src)
print("fix7 done")
