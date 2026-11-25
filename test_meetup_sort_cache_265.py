import copy
from scrapers import meetup_bands as mb

meetup_bands = mb
mb.clear_cache()
clock = [1000.0]
calls = []


def build():
    calls.append(1)
    return [{"key": "near", "label": "n", "items": [{"url": "a", "p": 3}, {"url": "b", "p": 1}]},
            {"key": "mid", "label": "m", "items": [{"url": "c", "p": 2}]}]


now = lambda: clock[0]
a = mb.cached_bands(("z", "1"), build, 600, now)
b = mb.cached_bands(("z", "1"), build, 600, now)
assert len(calls) == 1 and a is b, "hit"
mb.cached_bands(("z", "2"), build, 600, now)
assert len(calls) == 2, "different key misses"
clock[0] += 599
mb.cached_bands(("z", "1"), build, 600, now)
assert len(calls) == 2, "still fresh"
clock[0] += 2
mb.cached_bands(("z", "1"), build, 600, now)
assert len(calls) == 3, "expired rebuilds"

snap = copy.deepcopy(a)
c = mb.cached_bands(("z", "1"), build, 600, now)
s1 = mb.sort_cheapest_delivered(c, lambda l: l["p"])
s2 = mb.sort_most_cuts(c, lambda l: l["p"])
assert [l["url"] for l in s1[0]["items"]] == ["b", "a"]
assert [l["url"] for l in s2[0]["items"]] == ["a", "b"]
assert c == mb.cached_bands(("z", "1"), build, 600, now)
assert [l["url"] for l in c[0]["items"]] == ["a", "b"], "cached order untouched"
assert s1[0] is not c[0]
print("ok")
