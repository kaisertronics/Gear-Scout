"""Item 241: a capsule-only title with trailing decoration (**FREE SHIPPING**, !!!) is still
a lone capsule; real mics bundled with a capsule stay untagged."""
from scrapers.addon_part import addon_part

bad = 0

hidden = [
    "sE Electronics SE SE8-OMNI-CAP-PAIR Matched Pair of SE8 Omnidirectional Capsules **FREE SHIPPING**",
    "SE8 Omnidirectional Capsules - FREE SHIPPING!!!",
    "Matched pair of SE8 capsules *fast shipping*",
    "SE8 capsule free ship",
    "Replacement capsule",
    "Replacement capsule only",
    "Replacement capsules!",
    "Replacement capsule ***",
]
shown = [
    "Neumann M147 with K47 capsule",
    "Neumann M147 with K47 capsule **FREE SHIPPING**",
    "U87 capsule and shock mount",
    "U87 capsule and shock mount - free shipping!!!",
    "Neumann U87 Ai Condenser Microphone **FREE SHIPPING**",
    "Rode NT1 w/ capsule !!!",
]

for t in hidden:
    if not addon_part(t):
        print("FAIL should be capsule-only:", t)
        bad += 1
for t in shown:
    if addon_part(t):
        print("FAIL should stay a full mic:", t)
        bad += 1

print("FAILED" if bad else "OK")
raise SystemExit(1 if bad else 0)
