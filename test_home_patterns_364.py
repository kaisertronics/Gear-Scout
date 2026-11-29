from scrapers.enrich import is_monitor_only
from scrapers.mixed_lot import semicolon_lot, multi_item_lot
from scrapers.home_new_filter import strip_filter

MON = "2x Adam Audio T5V"
LOT = "Pro Audio Outboard Gear - EL8 Distressor; Soyuz Lakeside"

assert is_monitor_only(MON)
assert is_monitor_only("KRK Rokit 5 G4 pair")
assert not is_monitor_only("Neve 1073 preamp")
assert not is_monitor_only("Adam Audio headphones preamp")
assert semicolon_lot(LOT)
assert multi_item_lot(LOT)
assert not semicolon_lot("Neve 1073; works great")
assert not semicolon_lot("Mint condition; Original box")
assert not semicolon_lot("Neve 1073 preamp")

items = [{"title": MON}, {"title": LOT}, {"title": "Neve 1073 preamp"},
         {"title": MON + " starred", "favorite": True}]
for strip in ("new", "lots", "wanted_ads", "local"):
    out = [l["title"] for l in strip_filter(items, strip)]
    assert MON not in out, (strip, out)
    assert "Neve 1073 preamp" in out, (strip, out)
    if strip != "lots":
        assert LOT not in out, (strip, out)
    assert MON + " starred" in out, (strip, out)
print("OK test_home_patterns_364")
