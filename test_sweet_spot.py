from scrapers.sweet_spot import sweet_first, in_sweet_spot


def L(it):
    return it["at"]


def urls(rows):
    return [r["url"] for r in rows]


mic = "Neumann U87 microphone"
# in-range mic goes first within the same day
rows = [
    {"url": "a", "title": "Fender Stratocaster guitar", "price": "$500", "at": "2026-11-07T12:00"},
    {"url": "b", "title": mic, "price": "$900", "at": "2026-11-07T08:00"},
    {"url": "c", "title": "Neve 1073 preamp", "price": "$600", "at": "2026-11-07T07:00"},
]
assert urls(sweet_first(rows, L)) == ["b", "c", "a"], urls(sweet_first(rows, L))

# out of range mics not promoted
rows = [
    {"url": "a", "title": "Fender Stratocaster guitar", "price": "$500", "at": "2026-11-07T12:00"},
    {"url": "b", "title": mic, "price": "$1,200", "at": "2026-11-07T08:00"},
    {"url": "c", "title": mic, "price": "$200", "at": "2026-11-07T07:00"},
]
assert urls(sweet_first(rows, L)) == ["a", "b", "c"]

# a newer day still beats an older day's sweet item
rows = [
    {"url": "a", "title": "Fender Stratocaster guitar", "price": "$500", "at": "2026-11-07T12:00"},
    {"url": "b", "title": mic, "price": "$900", "at": "2026-11-06T08:00"},
]
assert urls(sweet_first(rows, L)) == ["a", "b"]

# non-gear untouched; bad prices safe
rows = [
    {"url": "a", "title": "Couch", "price": "$500", "at": "2026-11-07T12:00"},
    {"url": "b", "title": mic, "price": "call me", "at": "2026-11-07T11:00"},
    {"url": "c", "title": mic, "price": None, "at": "2026-11-07T10:00"},
    {"url": "d", "title": mic, "price": "", "at": "2026-11-07T09:00"},
    {"url": "e", "title": None, "price": 5, "at": "2026-11-07T08:00"},
]
assert urls(sweet_first(rows, L)) == ["a", "b", "c", "d", "e"]
assert not in_sweet_spot({"title": mic, "price": "abc"})
assert in_sweet_spot({"title": mic, "price": "$300"}) and in_sweet_spot({"title": mic, "price": "$950"})

# a failing date function leaves the order alone
assert urls(sweet_first(rows, lambda r: 1 / 0)) == ["a", "b", "c", "d", "e"]
print("ok")
