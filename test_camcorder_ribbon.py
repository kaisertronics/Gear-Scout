import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.enrich import is_accessory_only
from scrapers.ribbon_note import ribbon_note

fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails += 1


for t in ("Sony ECM-VG1 Microphone", "Sony ECM-XM1 Shotgun Microphone", "Rode VideoMic Pro Shotgun Microphone",
          "RODE VideoMic NTG"):
    check("accessory: " + t, is_accessory_only(t))
for t in ("Neumann U87 Ai Microphone", "Rode NT1 Condenser Microphone", "Sony C-800G Tube Microphone",
          "Sony ECM-100U Lavalier"):
    check("not accessory: " + t, not is_accessory_only(t))

for d in (None, "Great tube mic, mint, comes with power supply and shock mount.",
          "Large diaphragm tube condenser, vintage M-160 style voicing, Coles-like clarity, fat head sound."):
    check("MA-200 no note: %r" % (d,), ribbon_note("Mojave MA-200 Tube Condenser Microphone", d) is None)
for t, d in (("Royer R-121 Ribbon Microphone", None), ("Royer R-121", "Studio ribbon mic, works great")):
    check("Royer keeps note: %r" % (d,), bool(ribbon_note(t, d)))

print("fails", fails)
sys.exit(1 if fails else 0)
