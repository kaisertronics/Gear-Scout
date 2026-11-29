import json
import os
import tempfile

from scrapers import live_sound_check as ls

tmp = tempfile.mkdtemp()
p = os.path.join(tmp, "sw.json")
data = {
    "2026-11-27": {"old": {"count": 1, "max": 1, "titles": ["Old PA System"]}},
    "2026-11-28": {
        "gear": {"count": 6, "max": 6, "titles": [
            "Yamaha PA system 800W", "Neumann U87 mic", "Adjust-a-Stand Preamble",
            "JBL powered speaker pair", "DJ mixer Pioneer", "QSC subwoofer", "Stage Monitor wedge"]},
    },
}
with open(p, "w") as f:
    json.dump(data, f)

res = ls.leftovers(p)
titles = [r["title"] for r in res]
assert "Yamaha PA system 800W" in titles
assert "JBL powered speaker pair" in titles
assert "DJ mixer Pioneer" in titles
assert "QSC subwoofer" in titles
assert "Stage Monitor wedge" in titles
assert "Neumann U87 mic" not in titles
assert "Adjust-a-Stand Preamble" not in titles
assert "Old PA System" not in titles
assert all(r["strip"] == "gear" for r in res)
assert ls.leftovers(os.path.join(tmp, "missing.json")) == []
print("ok")
