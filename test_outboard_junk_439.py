"""Headphone mixers/amps, loose transistors and bare trade teasers fold away (Outboard, Local, Home);
real outboard stays."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.enrich import is_accessory_only

FOLD = [
    "Behringer P16-M Powerplay 16-channel personal mixer",
    "Behringer Powerplay P16-M Headphone Mixer",
    "Behringer HA8000 8-channel headphone amplifier",
    "Furman HDS-6 headphone distribution system",
    "PreSonus HP60 6-channel headphone mixing system",
    "Fairchild Semiconductor 2N6520 high-voltage PNP transistors",
    "Open to trades",
    "Just listed, open to trades",
    "Trade",
]
KEEP = [
    "Just listed, Lindell Audio Lin76 mono 1176 style compressor.",
    "Universal Audio 2-1176 Compressor/Limiter #206 (Used)",
    "Manley Labs Massive Passive Stereo Tube Equalizer",
    "VINTAGE Fairchild 664B EQ PASSIVE",
    "Pultec EQP-500x",
    "Neve 1073 preamp with headphone amp",
    "Open to trades - Neve 1073 DPX",
    "Apollo Twin X Duo",
]

bad = [t for t in FOLD if not is_accessory_only(t)] + [t for t in KEEP if is_accessory_only(t)]
if bad:
    print("FAIL:", bad)
    sys.exit(1)
print("OK: %d fold, %d kept" % (len(FOLD), len(KEEP)))
