import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.nickname_learner import learn_nicknames

r = learn_nicknames(["Advanced Audio CM12 (C12)"])
assert len(r) == 1, r
assert r[0]["nickname"] == "C12" and "CM12" in r[0]["model"], r
assert r[0]["suggestion"] == "C12"

r = learn_nicknames(["Neve 1073 aka Blue Stripe preamp", "Neve 1073 a.k.a. Blue Stripe preamp"])
assert len(r) == 1 and r[0]["count"] == 2, r

assert learn_nicknames(["Vanguard V13 Tube Condenser Microphone"]) == []
assert learn_nicknames(["Cranborne audio 500R8 interface rackmount $1100"]) == []

for junk in ["Neumann U87 (1985)", "Neumann U87 (black)", "AKG C414 (pair)", "Shure SM7B (mint)",
             "Shure SM7B (tested)", "UA 1176 (2 available)"]:
    assert learn_nicknames([junk]) == [], junk

assert learn_nicknames(["Advanced Audio CM12 (C12)"], ["c12"]) == []
assert learn_nicknames(["Advanced Audio CM12 (C12)"], ["Telex C12 mic"]) == []
assert learn_nicknames([None, "", "x"]) == []
print("ok")
