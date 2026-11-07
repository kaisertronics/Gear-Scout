from scrapers.enrich import is_accessory_only
from scrapers.wanted import is_cable_term
from scrapers.home_new_filter import cap_cables

is_cable = lambda l: bool(l.get("wanted_cable")) or (is_accessory_only(l["title"]) and is_cable_term(l["title"]))
cables = ["Neutrik NC3FXX", "Hosa XLR-807", "Mogami Gold XLR cable", "Canare L-4E6S 10ft XLR cable", "ProCo patch cable 5 ft"]
items = [{"title": "Neumann U87 Ai"}]
items += [{"title": t, "wanted_cable": True} for t in cables]
items.append({"title": "API 512c"})

kept, extra = cap_cables(items, is_cable)
print("kept:", [l["title"] for l in kept])
print("extra:", [l["title"] for l in extra])
assert len(extra) == 2
assert [l["title"] for l in extra] == cables[3:]
assert sum(1 for l in kept if is_cable(l)) == 3
assert items[0] in kept and items[-1] in kept
assert len(kept) + len(extra) == len(items)

kept, extra = cap_cables(items[:4], is_cable)
assert extra == [] and len(kept) == 4
print("OK")
