import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers.monitor_strip import is_monitor_parts_only, is_monitor_title
from scrapers.home_new_filter import strip_filter

PARTS = [
    "Yamaha NS-10M OEM Crossover Only",
    "Yamaha NS-10M (Pair) Cabinets/Crossovers",
    "Yamaha NS-10M cabinets only",
    "Yamaha NS-10M woofer only",
    "Yamaha NS-10M tweeter only",
]


def test_parts_detected():
    for t in PARTS:
        assert is_monitor_parts_only(t), t
        assert not is_monitor_title(t), t


def test_normal_pair_passes():
    t = "Yamaha NS-10M pair"
    assert not is_monitor_parts_only(t)
    assert is_monitor_title(t)


def test_cable_not_touched():
    assert not is_monitor_parts_only("Mogami XLR cable only")


def test_strip_filter_drops_parts_keeps_pair():
    rows = [{"title": t, "price": "$84.99"} for t in PARTS] + [{"title": "Yamaha NS-10M pair", "price": "$500"}]
    for strip in ("local", "feed", "deals", "new"):
        out = strip_filter(rows, strip)
        titles = [l["title"] for l in out]
        for t in PARTS:
            assert t not in titles, (strip, t)
        assert "Yamaha NS-10M pair" in titles, strip


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
