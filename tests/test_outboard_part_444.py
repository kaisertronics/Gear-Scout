"""Item 444: bare cards / ears / power-supply-only outboard parts fold out of Home strips."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scrapers.addon_part import home_accessory_junk

for t in ("Ward Beck M450 summing amp card", "Neve 8078 power supply only", "SSL rack ears only",
          "Neve 1073 input card", "API 500 module only", "Neve rack ear set", "Vintage mic preamp card"):
    assert home_accessory_junk(t), t
for t in ("Neve 1073 DPA preamp", "API 512c module", "Ward Beck M450 summing amp",
          "Rack unit with 4 cards", "Distressor", "Neve 1073 preamp module",
          "Apogee Symphony with Pro Tools card", "RME HDSPe AES sound card",
          "API 500 series module with power supply only"):
    assert not home_accessory_junk(t), t
print("ok")
