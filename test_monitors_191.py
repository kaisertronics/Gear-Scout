import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.home_new_filter import strip_filter

FOLD = ["Just listed, AVANTONE PRO CLA-10 ACTIVE STUDIO MONITOR PAIR",
        "Avantone Pro CLA-10A Active Studio Monitor Pair",
        "Neumann KH 120 Studio Monitors"]
KEEP = ["Avantone CV-12 Large Diaphragm Tube Microphone", "Avalon VT-737sp",
        "Avantone CK-1 mic", "Grace m905 monitor controller", "Neve 1073 preamp"]

ok = True
for strip in ("new", "hot", "local"):
    for t in FOLD:
        r = strip_filter([{"title": t}], strip)
        if r:
            ok = False
            print("FAIL not folded", strip, t)
    for t in KEEP:
        r = strip_filter([{"title": t}], strip)
        if not r:
            ok = False
            print("FAIL dropped", strip, t)
print("PASS" if ok else "FAILED")
sys.exit(0 if ok else 1)
