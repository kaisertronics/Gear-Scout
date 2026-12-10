"""Plain script: python3 tests/test_ship_estimate_577.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.ship_estimate import note


def L(title, desc="", src="Facebook Marketplace", **kw):
    d = {"title": title, "description": desc, "source_name": src}
    d.update(kw)
    return d


# mic that ships -> about $15
n = note(L("Neumann U87 microphone", "will ship"))
assert n and "$15" in n, n
assert "$30" in note(L("Grace m101 preamp", "can ship", "Craigslist"))
assert "$45" in note(L("Focusrite audio interface", "ships"))
assert "$60" in note(L("KRK Rokit speaker", "will ship"))

# no ship word / pickup only -> none
assert note(L("Neumann U87 microphone", "")) is None
assert note(L("Neumann U87 microphone", "local pickup only")) is None
assert note(L("Neumann U87 microphone", "will ship", "eBay")) is None

# heavy console -> none
assert note(L("SSL console 4000", "ships freight")) is None
assert note(L("Yamaha NS-10 pair", "free shipping")) is None

# unknown gear -> none
assert note(L("Vintage thing", "will ship")) is None

# never raises
assert note(None) is None
assert note({}) is None
assert note({"title": None, "description": None}) is None

# template: line shows without a shipping number, not with one
try:
    from jinja2 import Environment
    env = Environment()
    env.filters["ship_estimate"] = lambda l: note(l)
    tpl = env.from_string("{% if l.shipping is not number %}{% set s = l|ship_estimate %}{% if s %}X:{{ s }}{% endif %}{% endif %}")
    assert "X:Shipping about $15" in tpl.render(l=L("Shure SM7B mic", "will ship"))
    assert tpl.render(l=L("Shure SM7B mic", "will ship", shipping=12.0)) == ""
    assert tpl.render(l=L("Shure SM7B mic", "will ship", shipping=0)) == ""
except ImportError:
    pass
print("ok")
