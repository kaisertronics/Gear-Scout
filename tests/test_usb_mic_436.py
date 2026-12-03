"""Item 436: Shure MV6 gaming/podcast mics fold away like the MV7."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scrapers.enrich import is_accessory_only

assert is_accessory_only("Shure mv6 gaming/podcast/streaming microphone")
assert is_accessory_only("Shure MV7 USB Microphone")
assert not is_accessory_only("Neumann U87 Ai Condenser Microphone")
assert not is_accessory_only("Shure SM7B Dynamic Microphone")
assert not is_accessory_only("Shure SM137 Condenser Instrument Microphone")
print("ok")
