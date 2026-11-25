import re
import sys
import time
sys.path.append("/app")  # scrapers/templates come from the install; dashboard.py from this folder's copy
import dashboard as D

import os
if not os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(D.__file__)), "templates")):
    D.app.jinja_loader.searchpath = ["/app/templates"]  # test copy sits outside the install

H = {"X-GearScout-Test": "1"}


def norm(h):
    return re.sub(r"\s+", " ", h)


c = D.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True

D._html_ttl_cache.pop("learning", None)
t = time.time()
r1 = c.get("/learning", headers=H)
t1 = time.time() - t
assert r1.status_code == 200, r1.status_code
t = time.time()
r2 = c.get("/learning", headers=H)
t2 = time.time() - t
assert r2.status_code == 200
assert r1.data == r2.data, "repeat visit differs"
assert t2 < 1.0, t2
# same output as the direct (uncached) build
with D.app.test_request_context("/learning", headers=H):
    direct = D._learning_render()
assert norm(direct) == norm(r1.get_data(as_text=True)), "differs from direct build"
print("first %.1fs, repeat %.2fs, len %d" % (t1, t2, len(r1.data)))
print("OK")
