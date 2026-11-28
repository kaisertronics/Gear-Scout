from scrapers.stuffed_title import is_stuffed, tag
from scrapers import market_value as mv

POS = [
    "Neumann U47 U48 U67 U87 vintage microphone",
    "AKG C414 C12 C451 C24 condenser",
    "Neumann TLM103 KM184 U87 M149 mic",
    "AKG C12 / C24 / C28 tube mic",
]
NEG = [
    "Neumann U87 Ai",
    "AKG C414 XLS / XLII matched pair",
    "AKG C414 XLII",
    "Neumann U87 Ai U87ai",
    "Neumann TLM 103 and KM184",
    "AKG C451B with CK1 capsule",
    "Shure SM57 SM58 Beta 58",
    "Neumann U87 and U67 style mic",
]
bad = 0
for t in POS:
    if not is_stuffed(t) or tag(t) != "several models in one title" or not mv.skip_listing(t):
        print("FAIL pos", t)
        bad += 1
for t in NEG:
    if is_stuffed(t):
        print("FAIL neg", t)
        bad += 1
print("OK" if not bad else "FAILED %d" % bad)
