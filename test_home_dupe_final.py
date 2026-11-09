"""Home final dedupe: strips skip ads shown in New; same mic on two sites is one card."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.reposts import drop_already_shown, collapse_cross_site

fb = "https://www.facebook.com/marketplace/item/123/"
new = [{"title": "Audioscape D Comp", "price": "$1,150", "url": fb}]
strip = [{"title": "Audioscape D Comp", "price": "$1,150", "url": fb},
         {"title": "Audioscape D Comp", "price": "$1,150", "url": "https://www.facebook.com/marketplace/item/999/"},
         {"title": "Warm Audio WA-12 preamp", "price": "$400", "url": "https://www.facebook.com/marketplace/item/5/"}]
out = drop_already_shown(strip, new)
assert [l["url"] for l in out] == ["https://www.facebook.com/marketplace/item/5/"], out
assert drop_already_shown(strip, []) == strip
assert new[0]["url"] == fb  # New untouched

a = {"title": "Advanced Audio CM12se Tube Condenser Microphones - Near Sequential Pair (2013)", "price": "$1,299",
     "url": "https://www.ebay.com/itm/111", "seller": "sixstringsingmusic"}
b = {"title": "Advanced Audio CM12se Tube Condenser Microphones - Sequential Stereo Pair (2013)", "price": "$1,299",
     "url": "https://reverb.com/item/222-cm12se", "seller": "Six String Sing Music"}
merged = collapse_cross_site([a, b])
assert len(merged) == 1 and merged[0].get("other_links"), merged

c = {"title": "Neumann U87 Ai Large Diaphragm Condenser Microphone", "price": "$1,299", "url": "https://www.ebay.com/itm/333"}
d = {"title": "Shure SM7B Dynamic Vocal Microphone Broadcast", "price": "$1,299", "url": "https://reverb.com/item/444-sm7b"}
assert len(collapse_cross_site([c, d])) == 2
print("OK")
