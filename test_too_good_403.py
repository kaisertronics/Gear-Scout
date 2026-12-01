import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import too_good as tg


def L(pct, **kw):
    d = {"title": "AKG C12 Mid-50s", "comp": {"pct": pct, "label": "Used market"}}
    d.update(kw)
    return d


assert tg.needs_check(L(76), sold_n=0) is True
assert tg.label(L(76), sold_n=0) == tg.LABEL
assert tg.needs_check(L(70), sold_n=0) is True
assert tg.needs_check(L(69), sold_n=0) is False
assert tg.needs_check(L(76), sold_n=2) is False
assert tg.needs_check(L(76, seller_tag="trusted"), sold_n=0) is False
assert tg.needs_check(L(76, photo={"matches": "yes", "stock": False}), sold_n=0) is False
assert tg.needs_check(L(76, photo={"matches": "yes", "stock": True}), sold_n=0) is True
assert tg.needs_check({"title": "x", "price_ctx": {"deal": True, "pct_under": 80}}, sold_n=0) is True
assert tg.needs_check({"title": "x"}, sold_n=0) is False
assert tg.label(L(40), sold_n=0) is None
assert tg.needs_check(None) is False
print("ok")
