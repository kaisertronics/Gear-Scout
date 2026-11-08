"""Every Home strip must call the one shared junk filter (scrapers/home_new_filter.strip_filter).
Plain script: python test_home_strip_filters.py"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from scrapers.home_new_filter import HOME_STRIPS, strip_filter

src = open(os.path.join(HERE, "dashboard.py"), encoding="utf-8").read()
body = src[src.index("def _home_page("):src.index("def _proposals_view(")]

# 1. every strip the page hands to the template is listed, and calls the shared filter
ctx_line = re.search(r"ctx\.update\((.*?)\)\n    ctx = _fresh_lists", body, re.S).group(1)
passed = set(re.findall(r"(\w+)=", ctx_line))
strips_on_page = passed - {"new_cables", "mic_targets", "mic_count", "quiet_makers", "posting", "local_area"}
missing = sorted(strips_on_page - set(HOME_STRIPS))
assert not missing, "Home strips not listed in HOME_STRIPS: %s" % missing
for name in HOME_STRIPS:
    assert re.search(r'_sf\([^\n]*"%s"\)' % name, body), "Home strip '%s' skips the shared filter" % name
    print("ok strip:", name)

# 2. sample titles
def titles(items, strip, **kw):
    return [l["title"] for l in strip_filter(items, strip, **kw)]

cable = {"title": "Mogami XLR cable 20ft", "price": "$20", "source_name": "Craigslist"}
synth = {"title": "Eurorack modular synthesizer system with CV modules", "price": "$400", "source_name": "Craigslist"}
retail = {"title": "Universal Audio Apollo Twin X - Brand New in Box", "price": "$899", "source_name": "Sam Ash"}
good = {"title": "Neve 1073 preamp", "price": "$1500", "source_name": "Craigslist"}
mic = {"title": "Eurorack modular synth", "price": "$10", "mic": {"target": "x"}}

for strip in HOME_STRIPS:
    out = titles([cable, synth, retail, good, mic], strip)
    assert good["title"] in out, strip + ": dropped real gear"
    assert mic["title"] in out, strip + ": dropped a mic-focus hit"
    assert synth["title"] not in out or strip == "x", strip + ": kept a synth/CV box"

assert cable["title"] not in titles([cable], "new"), "cable should leave New"
assert cable["title"] in titles([cable], "new", cable_wanted=lambda l: True), "wanted cable should stay"
assert cable["title"] in titles([cable], "new", hide_accessories=False), "accessory filter switched off"
assert synth["title"] in titles([synth], "new", telex_names=lambda l: True), "Telex-named synth should stay"
try:
    strip_filter([good], "no_such_strip")
    raise SystemExit("unknown strip should fail")
except KeyError:
    pass
print("ALL OK")
