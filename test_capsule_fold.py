import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.addon_part import addon_part
from scrapers.home_new_filter import strip_filter

CAPS = ["sE Electronics SE8 Cardioid Capsule", "Peluso CEMC-6 matched stereo pair capsules"]
FULL = ["sE Electronics SE8 Pair Small Diaphragm Condenser Microphones",
        "sE Electronics SE8 Condenser Microphone", "Neumann U87 with capsule"]


def ad(t, **k):
    d = {"title": t, "url": "http://x/" + t, "price": 300}
    d.update(k)
    return d


def titles(r):
    return [l["title"] for l in r]


for t in CAPS:
    assert addon_part(t), t
for t in FULL:
    assert not addon_part(t), t

for t in CAPS:
    assert t not in titles(strip_filter([ad(t)], "new")), t
    assert t not in titles(strip_filter([ad(t, mic={"target": "se8"})], "new")), t  # mic-tagged too
    assert t in titles(strip_filter([ad(t, favorite=True)], "new")), t
    assert t in titles(strip_filter([ad(t)], "mods")), t

for t in FULL:
    assert t in titles(strip_filter([ad(t)], "new")), t

print("OK test_capsule_fold")
