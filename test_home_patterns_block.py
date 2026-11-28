from scrapers.enrich import is_accessory_only
from scrapers.odd_gear import drop_odd_gear, is_contradictory_dynamic


def kept(t):
    return bool(drop_odd_gear([{"title": t}]))


# 1. wireless capsule head is an accessory
assert is_accessory_only("Telefunken M80-WH Microphone Capsule Pink")
assert is_accessory_only("Shure SM58 wireless handheld replacement capsule")
# studio capsules keep their existing behavior (not newly forced)
for t in ("Neumann U87 Ai", "Telefunken M80 Microphone", "Shure QLX-D wireless system with handheld capsule",
          "EV RE20 Dynamic Microphone"):
    assert not is_accessory_only(t), t

# 2. condenser called "dynamic" is contradictory
bad = "Neumann XLR Professional Dynamic Microphone - TLM 103 MT"
assert is_contradictory_dynamic({"title": bad})
assert not kept(bad)
assert drop_odd_gear([{"title": bad, "favorite": True}])
for t in ("Neumann TLM 103 Condenser Microphone", "Neumann TLM 103 MT Studio Microphone",
          "Electro-Voice RE20 Dynamic Broadcast Microphone", "Shure SM7B Dynamic Microphone"):
    assert not is_contradictory_dynamic({"title": t}), t
    assert kept(t), t
print("OK")
