"""Show-time check: gem lane warns when an ad is unusually far under the used value."""
from scrapers import gem_lane

FAR = "Unusually far under the usual price: check it is the real model (not a clone, part or mislabel) before paying."
OLD = "Check the exact model and what's included."

rows = [
    {"title": "Neumann U87 condenser microphone", "url": "http://x/far", "price": "$150", "description": "great shape"},
    {"title": "Warm Audio WA-87 condenser microphone", "url": "http://x/near", "price": "$300", "description": "great shape"},
]
out = gem_lane.pick(rows, lambda t: 500, lambda t: True)
by = {r["url"]: r for r in out}
assert set(by) == {"http://x/far", "http://x/near"}, by.keys()

far = by["http://x/far"]
assert far["lane"]["pct"] == 70, far["lane"]
assert far["lane"].get("far_under") is True
assert far["finder_note"].endswith(FAR), far["finder_note"]
assert OLD not in far["finder_note"]

near = by["http://x/near"]
assert near["lane"]["pct"] == 40, near["lane"]
assert "far_under" not in near["lane"]
assert near["finder_note"].endswith(OLD), near["finder_note"]

print("ok")
