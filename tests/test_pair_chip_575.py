import os
import re
from scrapers.enrich import pair_chip


def test_positives():
    for t in ["Neumann KM184 matched pair", "Genelec 8030 pair", "Stereo Pair of KM184",
              "Yamaha NS10 (2 of 2)", "Adam A7X 2 of 2", "Pair of Rode NT5 mics"]:
        assert pair_chip(t) == "pair", t


def test_negatives():
    for t in ["Neumann U87 mic", "Pair of headphones Sony", "pair of XLR cables", "Mic repair service",
              "", None]:
        assert pair_chip(t) is None, t


def test_render():
    here = os.path.dirname(os.path.abspath(__file__))
    src = open(os.path.join(here, "..", "templates", "_listing_card.html"), encoding="utf-8").read()
    cond = [ln for ln in src.splitlines() if "l.kind_chip or" in ln][0]
    assert "l.pair_chip" in cond
    assert re.search(r"\{% if l\.pair_chip %\}<span class=\"flag\"[^>]*>.*pair</span>", src)
    try:
        from jinja2 import Template
    except ImportError:
        return
    chip = re.search(r"\{% if l\.pair_chip %\}.*?\{% endif %\}", src).group(0)
    assert "pair</span>" in Template(chip).render(l={"pair_chip": "pair"})
    assert Template(chip).render(l={"pair_chip": None}).strip() == ""


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
