from scrapers.home_new_filter import strip_filter
from scrapers.odd_gear import is_console_module

PAIR = {"title": "Pair of Yamaha PM 1000 Modules for Sale", "price": 400}


def titles(items, strip, **kw):
    return [l["title"] for l in strip_filter(items, strip, **kw)]


# dropped from a regular strip, kept on the parts strips
assert titles([PAIR], "new") == []
assert titles([PAIR], "parts_radar") == [PAIR["title"]]
assert titles([PAIR], "mods") == [PAIR["title"]]

# 500-series / lunchbox modules stay
for t in ("API 512c 500 series preamp module", "Neve 1073 500 series module", "Lunchbox module"):
    assert not is_console_module({"title": t}), t
    assert titles([{"title": t}], "new") == [t], t

# a whole console stays
whole = {"title": "Yamaha PM1000 mixing console"}
assert not is_console_module(whole)
assert titles([whole], "new") == [whole["title"]]

# Telex-wanted, starred and mic-focus keep it
assert titles([PAIR], "new", telex_names=lambda l: True) == [PAIR["title"]]
assert titles([dict(PAIR, favorite=True)], "new") == [PAIR["title"]]
assert titles([dict(PAIR, mic=True)], "new") == [PAIR["title"]]

print("OK")
