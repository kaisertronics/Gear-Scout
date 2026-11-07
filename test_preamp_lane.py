from scrapers.preamp_lane import is_lane_title, pick

assert is_lane_title("Neve 1073 preamp")
assert is_lane_title("Universal Audio Apollo Twin interface")
assert is_lane_title("Warm Audio WA73 mic pre")
assert is_lane_title("API 3124 channel strip")
assert is_lane_title("Mackie 1604 mixer")
assert is_lane_title("Presonus Studiolive console")
assert not is_lane_title("XLR cable for preamp")
assert not is_lane_title("Road case for mixer")
assert not is_lane_title("Neve 1073 preamp for parts")
assert not is_lane_title("WTB: mic preamp")
assert not is_lane_title("Fender Stratocaster guitar")
assert not is_lane_title(None)

rows = [
    {"url": "a", "title": "Focusrite Clarett 8Pre interface", "price": "$400"},
    {"url": "b", "title": "Focusrite Clarett 8Pre interface", "price": "$590"},
    {"url": "c", "title": "Focusrite Clarett 8Pre interface case", "price": "$100"},
    {"url": "d", "title": "Unknown preamp", "price": "$100"},
]
got = pick(rows, lambda t: 600 if "Clarett" in t else None, lambda t: True)
assert [r["url"] for r in got] == ["a"], got
assert got[0]["lane"]["pct"] == 33
print("ok")
