from scrapers.enrich import is_accessory_only
from scrapers.home_new_filter import drop_accessories

wanted = lambda l: bool(l.get("wanted_cable"))
items = [
    {"title": "Mogami Gold XLR cable 25ft"},
    {"title": "Neumann U87 Ai"},
    {"title": "Mogami Gold XLR cable 25ft", "wanted_cable": True},
    {"title": "Hosa XLR cable 10ft", "mic": {"target": "u87"}},
]
out = drop_accessories(items, is_accessory_only, wanted)
print("accessory flags:", [is_accessory_only(i["title"]) for i in items])
assert items[0] not in out
assert items[1] in out
assert items[2] in out
assert items[3] in out
assert len(drop_accessories(items, is_accessory_only, wanted, enabled=False)) == 4
print("OK")
