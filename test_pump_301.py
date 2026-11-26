import sys
sys.path.insert(0, '/tmp/gs')
from scrapers import odd_gear as og
assert og.is_power_tool({"title": "Just listed, Koolair AC Pump PM1000-115 Magnetic Drive"})
assert og.is_power_tool({"title": "Sump pump 1/3 hp"})
for t in ["Neumann U87 Ai", "Peavey PM1000 mixer", "Mackie 1604 VLZ", "Tube preamp pumping compressor"]:
    assert not og.is_power_tool({"title": t}), t
print("ok")
