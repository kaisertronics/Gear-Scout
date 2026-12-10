"""Adding the maker lanes to Hunt must not empty the main lanes (U87, Distressor, ...).
Needs Flask: run inside the dashboard container on a copy: python tests/test_hunt_maker_merge_dec10.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dashboard as D  # noqa: E402
from scrapers import hunt_board as HB  # noqa: E402


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def deco(listings):
    return list(listings)


def test_maker_lane_merge_keeps_main_lanes():
    sections = {k: [] for k in HB.select([], junk_fn=nojunk)}
    sections["maker:akg"] = []
    main = HB.select([row("Neumann U87 Ai", "$1,500"), row("Empirical Labs Distressor", "$1,100")], junk_fn=nojunk)
    sections.update(D._hunt_sections(main, sections, decorate=deco))
    assert len(sections["u87"]) == 1 and len(sections["distressor"]) == 1
    maker = {"maker:akg": [dict(row("AKG C414", "$500"), hunt={"price": 500.0})]}
    sections.update(D._only_lanes(D._hunt_sections(maker, sections, decorate=deco), maker))
    assert len(sections["u87"]) == 1, "the U87 lane was wiped by the maker-lane merge"
    assert len(sections["distressor"]) == 1
    assert len(sections["maker:akg"]) == 1


if __name__ == "__main__":
    test_maker_lane_merge_keeps_main_lanes()
    print("ok")
