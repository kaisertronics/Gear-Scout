"""Full-size consoles leave Home's New / Local and go to the preamp strip. Plain asserts."""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.odd_gear import is_big_console, split_big_consoles
from scrapers.home_new_filter import strip_filter

BIG = ["Mackie TT-24 24 channel digital mixer", "Mackie 32.4 console", "Mackie 24.4 8-bus mixer",
       "Mackie 40.8 Bus", "Mackie Onyx 32 mixer", "Mackie Onyx 1640i", "Soundcraft Series 5 32ch",
       "Soundcraft Ghost 32", "Allen & Heath ZED-24", "Allen and Heath GL2800", "Midas Venice 32",
       "Midas M32 digital console", "Allen & Heath 32 channel mixer", "Mackie 1604 VLZ"]
STAY = ["API 512c 500 series preamp", "Mackie 500 series lunchbox preamp", "Mackie 1202VLZ4 12 channel mixer",
        "Soundcraft Signature 12MTK", "Allen & Heath ZED-10FX", "Midas DL32 stage box",
        "Neve 1073 preamp", "Mackie TT-24 flight case", "Mackie Big Knob", "Soundcraft EPM8"]

for t in BIG:
    assert is_big_console({"title": t}), "should be big: " + t
for t in STAY:
    assert not is_big_console({"title": t}), "should stay: " + t

tt = {"title": "Mackie TT-24", "url": "u1"}
m32 = {"title": "Mackie 32.4", "url": "u2"}
pre = {"title": "API 500 series preamp module", "url": "u3"}
fav = {"title": "Mackie 32.4", "url": "u4", "favorite": True}
mic = {"title": "Mackie TT-24", "url": "u5", "mic": {"target": "x"}}
wnt = {"title": "Mackie 32.4", "url": "u6", "wanted": ["Mackie 32.4"]}

kept, moved = split_big_consoles([tt, m32, pre, fav, mic, wnt])
assert moved == [tt, m32], moved
assert kept == [pre, fav, mic, wnt], kept

for strip in ("new", "local"):
    out = strip_filter([tt, m32, pre], strip)
    assert [l["url"] for l in out] == ["u3"], (strip, out)
out = strip_filter([tt, pre], "preamp_lane")
assert [l["url"] for l in out] == ["u1", "u3"], out
print("test_big_consoles OK")
