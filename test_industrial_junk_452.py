import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.enrich import is_accessory_only

JUNK = [
    "1PCS Omron PLC Unit NS10-TV00-V2 Touch Screen Panel Module US Free TAX",
    "Siemens Simatic S7-300 CPU 315-2 DP",
    "Siemens HMI KTP700 Basic",
    "Mitsubishi FX3U-32MR PLC",
    "Delta DOP-B07S411 HMI",
    "Pro-face GP4501 NS-10 panel",
    "Allen-Bradley PanelView 600",
    "Keyence KV-N24 NS10",
    "Yaskawa servo drive SGDV NS-10",
]
AUDIO = [
    "Yamaha NS-10M Studio Monitors (pair)",
    "Yamaha NS10 Studio Monitor Speakers",
    "Siemens V72 Neve preamp module",
    "Siemens W295 EQ",
    "Telefunken V72 preamp",
    "Neumann U87",
]
for t in JUNK:
    assert is_accessory_only(t), "should be junk: " + t
for t in AUDIO:
    assert not is_accessory_only(t), "should be audio: " + t
print("ok", len(JUNK) + len(AUDIO))
