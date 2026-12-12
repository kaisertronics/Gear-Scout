import os
import sys
sys.path.insert(0, "/tmp/gs" if os.path.isdir("/tmp/gs/scrapers") else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers.enrich import is_not_audio

junk = [
    "Sony ZV-1 camera with its mini tripod and microphone windscreen",
    "Sony ZV-E10 vlogging kit with mic",
    "GoPro Hero 11 with mic adapter",
]
keep = [
    "Neumann U87 Ai large diaphragm condenser microphone",
    "Shure SM7B with windscreen",
    "Universal Audio Apollo Twin X",
    "Sony C-800G tube microphone",
]
for t in junk:
    assert is_not_audio(t), "should be off-topic: " + t
for t in keep:
    assert not is_not_audio(t), "should stay: " + t
print("camera junk ok", len(junk), len(keep))
