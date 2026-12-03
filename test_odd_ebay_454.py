import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.enrich import is_accessory_only, is_non_studio_junk

JUNK = [
    "1PCS TDK ZJYS81R5-2PL51T-G01 Power Module",
    "2PCS 6ES7 214-1AG40-0XB0 Module Tested",
    "Lot of 10 Relay Socket Connectors DIN Rail",
    "5 pieces M8 sensor cable straight 3 pin",
    "NEW Original 6ES7-315-2AH14 module",
    "NEW 6SN1118-0DM31 board",
    "10PCS Fuji FRN0010 control board",
]
AUDIO = [
    "New in box Neumann U87",
    "NEW Neumann U87 Ai",
    "New Shure SM7B",
    "1PCS Neumann U87 capsule",
    "Lot of 3 API 550A EQ modules",
    "2 pcs Rode NT1 microphones",
    "Lot of 4 vintage tube preamps",
    "New Original Universal Audio 1176",
    "Lot of 5 XLR cables",
    "NEW sealed studio monitors",
    "Neve 1073 preamp",
]
for t in JUNK:
    assert is_non_studio_junk(t), "should be junk: " + t
    assert is_accessory_only(t), "should fold as accessory: " + t
for t in AUDIO:
    assert not is_non_studio_junk(t), "should be audio: " + t
print("ok", len(JUNK) + len(AUDIO))
