from scrapers.mixed_lot import lot_of_several

YES = [
    "Studio Mics sE Electronics 4400 and Titan",
    "Shure SM57 & SM58 pair",
    "Pultec EQP-1A + 1176 compressor",
    "Neumann U87 and AKG C414 matched",
]
NO = [
    "Neumann TLM 103",
    "Neumann TLM 103 microphone with case",
    "Allen & Heath ZED-14",
    "Allen & Heath Xone",
    "Dolby & Friends Rack",
    "Mic and Stand",
    "Rack and Pinion",
    "Neumann U87 and Case",
    "Shure SM7B and shock mount",
    "Rode NT1 and Stand",
    "",
    None,
]
for t in YES:
    assert lot_of_several(t), t
for t in NO:
    assert not lot_of_several(t), t

# Render check of a card.
import dashboard
from flask import render_template_string

class Card(dict):
    def __missing__(self, key):
        return None


def render(title):
    with dashboard.app.test_request_context("/"):
        l = Card({"title": title, "url": "http://x/1", "price": "$500", "source_name": "Reverb", "id": "t1", "first_seen": "2026-11-20 10:00:00"})
        try:
            return render_template_string('{% from "_listing_card.html" import listing_card %}{{ listing_card(l) }}', l=l)
        except Exception as e:
            return "ERR " + repr(e)

html = render("Studio Mics sE Electronics 4400 and Titan")
assert "Lot of several items" in html, html[:300]
html2 = render("Neumann TLM 103")
assert "Lot of several items" not in html2
html3 = render("Allen & Heath ZED-14")
assert "Lot of several items" not in html3
print("ok")
