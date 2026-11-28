from scrapers.odd_gear import drop_odd_gear, is_lookalike_name


def kept(l):
    return bool(drop_odd_gear([l]))


assert not kept({"title": "Ward Beck 2026 Panel Signed Photo Lot", "wanted": ["Ward-Beck"]})
assert not kept({"title": "Beck Ward collectible figure", "wanted": ["Beck", "ward"]})
assert kept({"title": "Ward-Beck 8 channel mic preamp", "wanted": ["Ward-Beck"]})
assert not kept({"title": "Ward Beck 2026 Topps lot", "wanted": ["Ward-Beck"]})
assert kept({"title": "Ward Beck signed photo", "wanted": ["Ward-Beck", "Neve 1073"]})
assert kept({"title": "Ward Beck signed photo", "wanted": ["Ward-Beck"], "favorite": True})
assert kept({"title": "Ward Beck signed photo"})
assert not is_lookalike_name({"title": "x", "wanted": []})
print("OK")
