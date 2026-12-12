"""Headset / lavalier / lapel / clip-on mics are dropped from Home like other odd gear; studio mics stay."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from odd_gear import drop_odd_gear, is_headset_mic  # noqa: E402


def kept(title, **extra):
    return bool(drop_odd_gear([dict(title=title, **extra)]))


AKG = "AKG C520 Wired Condenser Headset Microphone, Black, Compact Lightweight Vocal"
assert is_headset_mic({"title": AKG})
assert not kept(AKG)
assert not kept("Shure WL93 Lavalier Microphone")
assert not kept("Sennheiser ME2 lapel mic")
assert not kept("Countryman E6 head-worn mic")
assert not kept("Shure BLX14 wireless bodypack headworn system")
assert not kept("Clip-on instrument microphone")
assert kept(AKG, favorite=True)
assert kept(AKG, mic=True)
assert drop_odd_gear([{"title": AKG}], wanted=lambda l: True)
assert kept("Neumann U87 Ai Large Diaphragm Condenser Microphone")
assert kept("Shure SM7B Dynamic Microphone")
assert kept("Royer R-121 Studio Ribbon Microphone")
assert not is_headset_mic({"title": None})
print("ok")
