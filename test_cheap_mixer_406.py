"""Item 406: cheap non-studio mixers are hidden from Local and Gem lane."""
from scrapers import cheap_mixer as cm
from scrapers import market_value

weak = {"value": None, "thin": True}
strong = {"value": 400, "thin": False}

# dropped
assert cm.is_cheap_mixer("Yamaha 01V digital mixer", 100, weak)
assert cm.is_cheap_mixer("Shure SCM262 mic mixer", 55, None)
assert cm.is_cheap_mixer("Behringer mixing console", "$120", {"value": 200, "thin": True})

# kept: not a mixer, or studio gear
assert not cm.is_cheap_mixer("Warm Audio WA73 preamp", 100, weak)
assert not cm.is_cheap_mixer("Presonus channel strip", 90, None)
assert not cm.is_cheap_mixer("dbx 160 compressor", 120, None)
assert not cm.is_cheap_mixer("Shure SM57 microphone", 60, None)
assert not cm.is_cheap_mixer("Focusrite Scarlett audio interface", 100, None)
# kept: priced 150+
assert not cm.is_cheap_mixer("Neve 5116 mixer", 900, weak)
assert not cm.is_cheap_mixer("SSL console", 5000, None)
assert not cm.is_cheap_mixer("API mixer", 150, None)
assert not cm.is_cheap_mixer("Mackie 1604 mixer", 300, weak)
# kept: strong comp
assert not cm.is_cheap_mixer("Yamaha 01V digital mixer", 100, strong)
# garbage in: never raises
assert not cm.is_cheap_mixer(None, None, None)
assert not cm.is_cheap_mixer("mixer", "abc", None)

# keep_rows with no comps available
market_value.value = lambda t, d=None: (None, 0)
market_value.value_support = lambda t: {"thin": True}
rows = [{"title": "Yamaha 01V digital mixer", "p": 100}, {"title": "Shure SCM262 mic mixer", "p": 55},
        {"title": "Mackie 1604 mixer", "p": 300}, {"title": "Neve preamp", "p": 90}]
kept = cm.keep_rows(rows, lambda r: r["p"])
assert [r["title"] for r in kept] == ["Mackie 1604 mixer", "Neve preamp"], kept
print("ok")
