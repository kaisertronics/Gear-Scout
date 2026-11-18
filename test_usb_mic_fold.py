"""Podcast/USB mics and entry interfaces fold away like accessories; studio gear doesn't."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.enrich import is_accessory_only

FOLD = ["Shure MV7 USB/XLR Podcast Microphone", "Focusrite Scarlett OctoPre 8-channel preamp",
        "Universal Audio Volt 1 USB audio interface", "Blue Yeti USB Microphone Silver"]
KEEP = ["Neumann U87 Ai large diaphragm microphone", "Royer R-121 ribbon microphone",
        "Universal Audio Apollo Twin X Duo", "Focusrite ISA 428 preamp"]

bad = [t for t in FOLD if not is_accessory_only(t)] + [t for t in KEEP if is_accessory_only(t)]
if bad:
    print("FAIL:", bad)
    sys.exit(1)
print("OK: %d fold, %d kept" % (len(FOLD), len(KEEP)))
