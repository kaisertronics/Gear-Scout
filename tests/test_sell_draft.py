"""Sell-my-gear ad drafts."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scrapers import sell_draft

d = sell_draft.draft("Neumann U87 Ai", 2287)
assert d["title"] == "Neumann U87 Ai - great condition, works perfectly"
assert d["price"] == "2285"
assert 3 <= len(d["body"].splitlines()) <= 5
assert sell_draft.draft("Shure SM7B", None)["price"] == ""
assert sell_draft.draft("Shure SM7B", "junk")["price"] == ""
assert sell_draft.draft(None, 100)["title"]
items = [{"status": "bought", "title": "Neve 1073"}, {"status": "sold", "title": "SM57"}, {"status": "bought"}]
out = sell_draft.owned_drafts(items, lambda t: (1203, 4))
assert len(out) == 1 and out[0]["price"] == "1205"
assert sell_draft.owned_drafts(None, None) == []
print("ok")
