"""Entry-level portable recorders and small mixers (DP-03, MG10XUF ...) stay out of Home's
New strip; Neve / API / big consoles stay. Run inside the dashboard container (cwd = project copy)."""
import sys
sys.path.insert(0, ".")
from scrapers.odd_gear import drop_odd_gear

HIDE = ["Tascam DP-03 portable 8-track recorder", "Yamaha MG10XUF 10-channel mixer with USB and effects",
        "Tascam DP-006 digital portastudio", "Yamaha MG10XU mixer", "Yamaha MG12XU 12 input mixer",
        "Yamaha MG10 mixer", "Tascam Portastudio 424 MKII", "Zoom R16 multitrack recorder",
        "Zoom LiveTrak L-12 mixer recorder"]
KEEP = ["Neve 5316 console 16 channel", "API 1608 console", "Neve 8026 mixing console",
        "Mackie 1604 VLZ mixer", "Allen & Heath GL2800 mixing console", "Midas Heritage 3000",
        "SSL 4000 G+ console", "Yamaha MG16XU mixer", "Yamaha NS-10 monitors", "Tascam 388 reel to reel"]


def mk(t, i, **kw):
    d = {"title": t, "url": "https://example.com/" + str(i), "price": "$300"}
    d.update(kw)
    return d


fails = []
out = [l["title"] for l in drop_odd_gear([mk(t, i) for i, t in enumerate(HIDE)])]
fails += [("not hidden", t) for t in HIDE if t in out]
out = [l["title"] for l in drop_odd_gear([mk(t, i) for i, t in enumerate(KEEP)])]
fails += [("wrongly hidden", t) for t in KEEP if t not in out]

# a Telex term naming the gear keeps it; a star keeps it too
named = drop_odd_gear([mk(HIDE[0], 1, wanted=["DP-03"])], lambda l: bool(l.get("wanted")))
if not named:
    fails.append(("telex-named", HIDE[0]))
if not drop_odd_gear([mk(HIDE[1], 2, favorite=True)]):
    fails.append(("starred", HIDE[1]))

# the shared Home filter does the same
try:
    from scrapers.home_new_filter import HOME_STRIPS, strip_filter
    for strip in HOME_STRIPS:
        got = [l["title"] for l in strip_filter([mk(t, i) for i, t in enumerate(HIDE)], strip,
                                                is_accessory=lambda t: False,
                                                cable_wanted=lambda l: False, telex_names=None)]
        fails += [("strip " + strip, t) for t in HIDE if t in got]
except ImportError:
    print("home_new_filter not importable here; skipped")

print("FAIL" if fails else "PASS", fails)
sys.exit(1 if fails else 0)
