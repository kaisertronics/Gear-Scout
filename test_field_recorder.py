"""Field recorders (Tascam DR, Zoom H/F, MixPre) are dropped from Home like other odd gear."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scrapers"))
from odd_gear import drop_odd_gear, is_field_recorder  # noqa: E402


def kept(title, **extra):
    return bool(drop_odd_gear([dict(title=title, **extra)]))


assert not kept("Tascam DR600 handheld recorder")
assert not kept("Tascam DR-40X 4-track recorder")
assert not kept("Zoom H6 recorder")
assert not kept("Zoom H1n handy recorder")
assert not kept("Zoom F6 field recorder")
assert not kept("Sound Devices MixPre-6 II")
assert kept("Zoom H6 recorder", favorite=True)
assert kept("Zoom H6 recorder", mic=True)
assert not kept("Zoom H6 recorder") and drop_odd_gear([{"title": "Zoom H6 recorder"}], wanted=lambda l: True)
assert kept("Neve 1073 preamp")
assert kept("Tascam US-2x2 interface")
assert kept("Universal Audio 610 preamp")
assert kept("Zoom ARQ AR-96 studio unit")
assert kept("Sound Devices 633 mixer")
assert not is_field_recorder({"title": None})
print("ok")
