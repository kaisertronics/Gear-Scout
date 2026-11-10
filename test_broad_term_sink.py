import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.home_new_filter import sink_broad_matches


def ad(n, day, wanted):
    return {"url": n, "first_seen": day + "T10:00:00", "wanted": wanted}


items = [
    ad("a", "2026-11-10", ["SSL"]),
    ad("b", "2026-11-10", ["ssl 4000"]),
    ad("c", "2026-11-10", ["ssl", "api 512c"]),
    ad("d", "2026-11-10", []),
    ad("e", "2026-11-09", ["phoenix audio"]),
    ad("f", "2026-11-09", ["neve 1073"]),
]
out = [l["url"] for l in sink_broad_matches(items, ["ssl", "phoenix audio"])]
assert out == ["b", "c", "d", "a", "f", "e"], out
assert sorted(out) == sorted(l["url"] for l in items)
assert [l["url"] for l in sink_broad_matches(items, [])] == [l["url"] for l in items]
assert sink_broad_matches([], ["ssl"]) == []
print("ok")
