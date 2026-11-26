import sys
sys.path.insert(0, "/Users/blakekaiser/Documents/gear-scout")
from scrapers import odd_gear

pos = [
    "Biamp Tesira SERVER-IO",
    "Biamp Nexia CS conferencing DSP",
    "Biamp Audia Flex",
    "Symetrix Jupiter 8",
    "Symetrix Radius 12x8 EX",
    "Symetrix Edge DSP",
    "Symetrix SymNet Composer",
    "dbx ZonePRO 640m",
    "dbx zone pro 1260",
    "Crown DriveCore Install 4x300N",
    "Crown Drive Core amp",
    "BSS Soundweb London BLU-100",
]
neg = [
    "Symetrix 528E voice processor",
    "Symetrix 528 voice processor",
    "dbx 266xs compressor",
    "Crown D-75 amp",
    "Neve 1073 DPX preamp",
]
for t in pos:
    assert odd_gear.is_pa_dsp({"title": t}), t
for t in neg:
    assert not odd_gear.is_pa_dsp({"title": t}), t
print("ok")
