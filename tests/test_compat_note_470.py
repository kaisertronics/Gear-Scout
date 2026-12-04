import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.mac_compat import note

MATCH = [
    ("Universal Audio Apollo Twin MkII Duo Thunderbolt 2", "Thunderbolt 2"),
    ("UA Apollo Twin 1st gen Duo", "Thunderbolt 1"),
    ("Universal Audio Apollo x6 Thunderbolt 3 interface", "Thunderbolt 3"),
    ("Apollo Twin X Duo Heritage Edition", "Thunderbolt 3"),
    ("Universal Audio Arrow", "Thunderbolt 3"),
    ("Apollo 8 FireWire interface", "FireWire"),
    ("RME Fireface 800", "FireWire"),
    ("PreSonus FireStudio Project", "FireWire"),
    ("Focusrite Scarlett 2i2 3rd Gen", "USB-C"),
    ("Focusrite Scarlett Solo 2nd gen", "USB-A"),
    ("Focusrite Clarett+ 8Pre", "USB-C"),
    ("Universal Audio Volt 276", "USB-C"),
    ("MOTU M4 USB audio interface", "USB-C"),
]
QUIET = [
    "Neumann U87 Ai microphone",
    "Universal Audio 610-B tube preamp",
    "Focusrite ISA 428 preamp",
    "Yamaha HS8 studio monitors pair",
    "Apollo Twin USB Duo",
    "Apollo Twin Duo",  # generation not stated: unsure
    "Apollo Twin X flight case",
    "Thunderbolt cable 2m",
    "Universal Audio LA-2A compressor",
    "",
]


def run():
    bad = []
    for t, want in MATCH:
        n = note(t)
        if want == "USB-A":
            ok = "USB-A" in n
        else:
            ok = want in n
        if not ok:
            bad.append(("expected " + want, t, n))
    for t in QUIET:
        if note(t):
            bad.append(("should be quiet", t, note(t)))
    if note(None) != "":
        bad.append(("None title", "", note(None)))
    return bad


if __name__ == "__main__":
    b = run()
    print("FAIL" if b else "OK", b)
    sys.exit(1 if b else 0)
