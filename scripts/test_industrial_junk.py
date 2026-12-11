import os
import sys
sys.path.insert(0, "/tmp/gs" if os.path.isdir("/tmp/gs/scrapers") else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers.enrich import is_not_audio

junk = [
    "MITSUBISHI Motor Controller Inverter 16A72-28010 PM-1000 IVA1-48",
    "Allen Bradley PLC module 1756",
    "Yaskawa VFD variable frequency drive 5hp",
    "Hydraulic pump 3000psi",
]
keep = [
    "Yamaha PM1000 Mixing Console",
    "Neve 1073 preamp with polarity invert",
    "Shure SM7B microphone",
    "API 512c mic pre",
    "Radial JDI passive DI box",
]
for t in junk:
    assert is_not_audio(t), "should be off-topic: " + t
for t in keep:
    assert not is_not_audio(t), "should stay: " + t
print("industrial junk ok", len(junk), len(keep))
