"""Item 460: Local page hides sub-$30 ads unless the title names a studio brand."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scrapers import cheap_floor


def row(title, price):
    return {"title": title, "price": price}


assert not cheap_floor.keep_row(row("Sony F-98 microphone", "$10"))
assert not cheap_floor.keep_row(row("Old karaoke mic", "$5"))
assert cheap_floor.keep_row(row("Shure SM57 dynamic microphone", "$25"))
assert cheap_floor.keep_row(row("Neumann U87", "$20"))
assert cheap_floor.keep_row(row("Sony F-98 microphone", "$45"))
assert cheap_floor.keep_row(row("Mystery mic", None))
rows = [row("Sony F-98 microphone", "$10"), row("Shure SM57", "$25"), row("Neumann U87", "$2000")]
assert [r["title"] for r in cheap_floor.apply(rows)] == ["Shure SM57", "Neumann U87"]
assert cheap_floor.apply(None) is None  # errors never break the page
print("ok")
