import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from scrapers.rack_units import units

POS = {
    "Empyrean 2U compressor": "2U",
    "dbx 160A 1RU": "1U",
    "Distressor 3U": "3U",
    "API 2500 2-U": "2U",
    "Preamp 4 RU rack": "4U",
    "Thing 2 rack units": "2U",
    "Mixer 5U": "5U",
}
NEG = [
    "Neumann U87 Ai",
    "Neumann U 67",
    "AKG C414",
    "rackmount preamp",
    "Shure SM7B",
    "Neumann U47 tube mic",
    "AKG C414U",
    "",
    None,
]

for t, want in POS.items():
    got = units(t)
    assert got == want, (t, got, want)
for t in NEG:
    got = units(t)
    assert got is None, (t, got)
print("ok")
