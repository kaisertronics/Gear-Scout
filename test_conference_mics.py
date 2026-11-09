"""Conference / ceiling-array mics are dropped from Home like other odd gear."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scrapers"))
from odd_gear import drop_odd_gear, is_conference_mic  # noqa: E402


def kept(title, **extra):
    return bool(drop_odd_gear([dict(title=title, **extra)]))


assert not kept('Lot Of 4 Shure MXA910W 24&#34; Microflex Advanced Wired Ceiling Array Microphone')
assert not kept("Shure MXA310 table array microphone")
assert not kept("Sennheiser TeamConnect Ceiling 2")
assert not kept("Shure Microflex MX412 gooseneck conference mic")
assert not kept("Biamp Devio conferencing mic")
assert kept("Shure MXA910W ceiling array", favorite=True)
assert kept("Shure MXA910W ceiling array", mic=True)
assert drop_odd_gear([{"title": "Shure MXA910W ceiling array"}], wanted=lambda l: True)
assert kept("Neumann TLM 103 condenser microphone")
assert kept("AKG C414 XLS")
assert kept("Shure SM7B dynamic microphone")
assert not is_conference_mic({"title": None})
print("ok")
