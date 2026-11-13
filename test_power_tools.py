from scrapers.odd_gear import is_power_tool, drop_odd_gear

hits = [
    "BAUER 15 Amp Hex Lower-Wall Breaker Hammer",
    "Bauer 15 Amp 1-1/8 in. Hex 40 lb. Breaker Hammer",
    "Electric Jack Hammer",
    "Demolition hammer kit",
    "Bauer 15 Amp Heavy Duty 35 lb Tool",
]
misses = [
    "Bauer Audio BA-1 preamp",
    "Bauer Audio tube preamp",
    "Neumann U87",
    "Shure SM57",
    "Universal Audio 1176",
    "API 512c preamp",
    "Neve 1073 preamp 15 lb",
]
for t in hits:
    assert is_power_tool({"title": t}), t
for t in misses:
    assert not is_power_tool({"title": t}), t
assert not is_power_tool({})

items = [{"title": t} for t in hits]
assert drop_odd_gear(items) == []
assert drop_odd_gear(items, lambda l: True) == items
keep = [{"title": t} for t in ("Neumann U87", "Universal Audio 1176", "Bauer Audio BA-1 preamp")]
assert drop_odd_gear(keep) == keep
fav = {"title": hits[0], "favorite": True}
assert drop_odd_gear([fav]) == [fav]
print("OK")
