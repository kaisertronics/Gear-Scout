from scrapers.odd_gear import is_guitar_amp_gear, drop_odd_gear

hits = [
    "Universal Audio Ox Amp Top Box",
    "OX Amp Top Box",
    "UA Ox Box",
    "Senheiser guitar mics e609",
    "Sennheiser e609",
    "Sennheiser e 609 silver",
    "Sennheiser e606",
    "Sennheiser e906",
]
misses = [
    "Sennheiser MD 421",
    "Sennheiser MKH 416",
    "Sennheiser e945",
    "Neumann U87",
    "UA Apollo",
    "Universal Audio 1176",
    "Universal Audio LA-2A",
    "Neumann TLM 103",
    "Shure SM57",
    "Shure SM58",
]
for t in hits:
    assert is_guitar_amp_gear({"title": t}), t
for t in misses:
    assert not is_guitar_amp_gear({"title": t}), t
assert not is_guitar_amp_gear({})

items = [{"title": t} for t in hits]
assert drop_odd_gear(items) == []
assert drop_odd_gear(items, lambda l: True) == items
fav = {"title": "Sennheiser e609", "favorite": True}
assert drop_odd_gear([fav]) == [fav]
mic = {"title": "Sennheiser e609", "mic": "e609"}
assert drop_odd_gear([mic]) == [mic]
print("OK")
