import os
import re
from scrapers.enrich import condition_chip


def test_mint_cheap():
    assert condition_chip("Neumann U87 mint condition", "", 60) == "mint"
    assert condition_chip("Neumann U87", "Like new, unused", 50) == "mint"


def test_mint_normal_price():
    assert condition_chip("Neumann U87 mint", "", 20) is None
    assert condition_chip("Neumann U87 mint", "", 45) is None  # exactly 55% of comp


def test_repair_full_price():
    assert condition_chip("Neumann U87 for parts", "", 5) == "repair"
    assert condition_chip("SM7B", "not working, untested", -10) == "repair"


def test_repair_cheap_ok():
    assert condition_chip("Neumann U87 broken", "", 50) is None


def test_edges():
    assert condition_chip("mint", "", None) is None
    assert condition_chip("mint but broken", "", 70) is None
    assert condition_chip(None, None, 70) is None
    assert condition_chip("Neumann U87", "", 70) is None


def test_render():
    here = os.path.dirname(os.path.abspath(__file__))
    src = open(os.path.join(here, "..", "templates", "_listing_card.html"), encoding="utf-8").read()
    cond = [ln for ln in src.splitlines() if "l.kind_chip or" in ln][0]
    assert "l.cond_chip" in cond
    assert "mint wording, price far under comp: check" in src
    assert "needs-repair wording, price near full value" in src


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
