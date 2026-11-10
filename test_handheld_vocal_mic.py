"""Handheld stage/vocal dynamic mics are dropped from Home like other odd gear; studio mics stay."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scrapers"))
from odd_gear import drop_odd_gear, is_handheld_vocal_mic  # noqa: E402


def kept(title, **extra):
    return bool(drop_odd_gear([dict(title=title, **extra)]))


V3 = "sE Electronics V3 Handheld Cardioid Dynamic Microphone 2010s Black"
V8 = "V8 GRAPHITE GRAY! sE Electronics - Premium Dynamic Handheld Vocal Microphone - DMCV8 Supercardioid Capsule"
assert not kept(V3)
assert not kept(V8)
assert not kept("Shure SM58 vocal mic")
assert not kept("Shure Beta 58A")
assert not kept("Shure SM57 dynamic")
assert not kept("Sennheiser e835 handheld")
assert not kept("Sennheiser e935 vocal")
assert kept(V3, favorite=True)
assert kept(V3, mic=True)
assert drop_odd_gear([{"title": V3}], wanted=lambda l: True)
assert kept("Shure SM7B Dynamic Vocal Microphone")
assert kept("Electro-Voice RE20 Dynamic Broadcast Mic")
assert kept("Sennheiser MD421 Dynamic Microphone")
assert kept("Heil PR40 Dynamic Studio Microphone")
assert kept("Beyerdynamic M160N(C) Ribbon Mic w/ Case & Clip")
assert kept("Neumann U87 condenser")
assert kept("Telefunken tube condenser mic")
assert not is_handheld_vocal_mic({"title": None})
print("ok")
