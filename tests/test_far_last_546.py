import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers.far_last import far_last

FB = "FB Marketplace — Test"


def ad(t, dist, desc="", src=FB):
    return {"title": t, "distance": dist, "description": desc, "source_name": src}


def test_far_fb_pickup_moves_after():
    a, b, c = ad("A", 2000), ad("B", 50), ad("C", 300)
    out = far_last([a, b, c])
    assert out == [b, c, a]


def test_ships_ad_stays():
    a, b = ad("A", 2000, "will ship anywhere, shipping available"), ad("B", 50)
    assert far_last([a, b]) == [a, b]


def test_order_preserved_and_length():
    items = [ad("n%d" % i, 10 + i) for i in range(5)]
    items.insert(2, ad("far1", 1800))
    items.insert(4, ad("far2", 2500))
    out = far_last(items)
    assert len(out) == len(items)
    assert [x["title"] for x in out] == ["n0", "n1", "n2", "n3", "n4", "far1", "far2"]


def test_bad_input_unchanged():
    assert far_last(None) is None
    bad = [1, 2]
    assert far_last(bad) is bad


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
