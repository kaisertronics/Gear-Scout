import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.odd_gear import drop_odd_gear, wanted_by_main_gear


def wanted(l):
    from scrapers.odd_gear import wanted_by_main_gear as w
    return bool(l.get("wanted")) and w(l)


dj = {"title": "Serato Scratch Live Rane SL1 DJ bundle with Legacy SSL Drivers", "wanted": ["ssl"]}
ssl = {"title": "SSL Matrix 2 analog console", "wanted": ["ssl"]}
ssl2 = {"title": "Vintage Serato style mixer, SSL XLogic SuperAnalogue", "wanted": ["ssl"]}
side_for = {"title": "Rane SL1 interface for SSL consoles", "wanted": ["ssl"]}

out = drop_odd_gear([dj, ssl, ssl2, side_for], wanted)
titles = [l["title"] for l in out]
assert dj["title"] not in titles, "Serato/Rane bundle should be dropped"
assert side_for["title"] not in titles, "'for SSL' side phrase should be dropped"
assert ssl["title"] in titles and ssl2["title"] in titles, "real SSL titles must be kept"
assert wanted_by_main_gear(ssl) and not wanted_by_main_gear(dj)
print("OK")
