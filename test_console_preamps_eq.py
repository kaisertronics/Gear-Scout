from scrapers.home_new_filter import strip_filter
from scrapers.odd_gear import is_console_module

YAM = {"title": "Yamaha PM 1000 Preamps & EQ's", "price": 600}


def titles(items, strip, **kw):
    return [l["title"] for l in strip_filter(items, strip, **kw)]


# caught: dropped from Home New, kept on the parts strips
assert is_console_module(YAM)
assert is_console_module({"title": "Mackie 32x8 EQs and preamps"})
assert titles([YAM], "new") == []
assert titles([YAM], "parts_radar") == [YAM["title"]]

# Telex term naming it rescues it
assert titles([YAM], "new", telex_names=lambda l: True) == [YAM["title"]]

# 500-series preamps stay normal studio gear
for t in ("API 512c 500 series preamp", "Neve 1073 style preamp module"):
    assert not is_console_module({"title": t}), t
    assert titles([{"title": t}], "new") == [t], t

# titles with console / mixer wording are unchanged (whole desk stays)
for t in ("Yamaha PM1000 console with preamps and EQs", "Soundcraft mixer with preamps"):
    assert not is_console_module({"title": t}), t
assert is_console_module({"title": "Pair of Yamaha PM 1000 Modules for Sale"})

print("OK")
