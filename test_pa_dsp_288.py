import sys
sys.path.insert(0, "/tmp/gs")
from scrapers import odd_gear

dsp = {"title": "BSS Soundweb London BLU-100 Signal Processor 12x8 BLU link Audio DSP Working",
       "wanted": ["link audio"]}
pre = {"title": "Neve 1073 DPX preamp", "wanted": ["neve"]}
star = dict(dsp, favorite=True)
w = odd_gear.wanted_by_main_gear
out = odd_gear.drop_odd_gear([dsp, pre, star], wanted=w)
titles = [x["title"][:12] + ("*" if x.get("favorite") else "") for x in out]
assert titles == ["Neve 1073 DP", "BSS Soundweb*"], titles
assert odd_gear.is_pa_dsp(dsp) and not odd_gear.is_pa_dsp(pre)
print("ok")
