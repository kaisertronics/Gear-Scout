from scrapers.odd_gear import is_camera_aviation_gear, drop_odd_gear

hits = [
    "Sony fx30 hot-shoe microphone mount",
    "Sony FX3 camera rig cage",
    "DJI RS3 gimbal stabilizer",
    "DJI drone Mavic 3",
    "Clear-Com intercom beltpack",
    "Aviation headset Bose A20",
    "David Clark H10-13 Headset (Aircraft)",
    "Camera hot shoe adapter",
]
misses = [
    "Sony C-800G condenser microphone",
    "Neumann U87",
    "Shure SM57",
    "Universal Audio 1176",
    "Sony C-37A tube microphone",
]
for t in hits:
    assert is_camera_aviation_gear({"title": t}), t
for t in misses:
    assert not is_camera_aviation_gear({"title": t}), t
assert not is_camera_aviation_gear({})

items = [{"title": t} for t in hits]
assert drop_odd_gear(items) == []
assert drop_odd_gear(items, lambda l: True) == items
# SM57 is dropped by a different, older guard (handheld vocal mic), so it is not in this list.
keep = [{"title": t} for t in misses if "SM57" not in t]
assert drop_odd_gear(keep) == keep
fav = {"title": hits[0], "favorite": True}
assert drop_odd_gear([fav]) == [fav]
print("OK")
