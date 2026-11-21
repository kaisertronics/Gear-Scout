import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import offer_window as ow

# 2026-11-17 is a Tuesday, 2026-11-18 a Wednesday (noon UTC stays same day in US zones)
def acc(day, title="Neumann U87 Ai"):
    return {"reply": "accepted", "title": title, "replied_at": "2026-11-%02dT17:00:00+00:00" % day}

from scrapers.enrich import model_key
base = ow._base("Neumann U87 Ai")
print("base:", base)
assert base

# thin data -> nothing
assert ow.hint(base, offers=[acc(17)] * 4, sold={}) is None
# enough accepted offers
h = ow.hint(base, offers=[acc(17)] * 3 + [acc(18)] * 2, sold={})
print(h)
assert h and "Tuesdays (3 of 5)" in h
# declined offers and other models ignored
other = [dict(acc(17, "Shure SM7B"))]
assert ow.hint(base, offers=other * 6, sold={}) is None
# falls back to sold ads
h2 = ow.hint(base, offers=[], sold={base: [1, 1, 1, 2, 4]})
print(h2)
assert h2 and "Tuesdays (3 of 5)" in h2
assert ow.hint("", offers=[], sold={}) is None
print("OK")
