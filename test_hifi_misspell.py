from scrapers.enrich import is_hifi, _HIFI
from scrapers.home_new_filter import strip_filter

HIFI = [
    "Herman Kardon Citation Eleven Vintage Stereo Preamp",
    "Hartman Kardon Citation 11 preamp",
    "Harmon Kardon Citation Twelve",
    "Vintage Stereo Preamp tube",
    "Vintage stereo amplifier",
    "Stereo preamp black faceplate",
]
STUDIO = [
    "Avalon VT-737sp",
    "Neve 1073 preamp",
    "API 512c preamp",
    "Universal Audio 610 tube preamp",
    "Vintage stereo preamp for studio recording",
]

for t in HIFI:
    assert is_hifi(t), t
for t in STUDIO:
    assert not is_hifi(t), t
assert _HIFI.search("Herman Kardon Citation Eleven")

# Home strips apply it
rows = [{"title": t, "price": "$900"} for t in HIFI + STUDIO]
for strip in ("new", "hot", "local", "preamp_lane", "deals"):
    kept = [l["title"] for l in strip_filter(rows, strip)]
    for t in HIFI:
        assert t not in kept, (strip, t)
    for t in ("Avalon VT-737sp", "Neve 1073 preamp", "API 512c preamp", "Universal Audio 610 tube preamp"):
        assert t in kept, (strip, t)
fav = strip_filter([{"title": HIFI[0], "favorite": 1}], "new")
assert len(fav) == 1
print("ok")
