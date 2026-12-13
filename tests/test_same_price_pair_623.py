"""Item 623 tests. Run: python tests/test_same_price_pair_623.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from scrapers.same_price_pair import tag_same_price_pairs


def card(url, seller, price, title="Neumann U87 Ai microphone"):
    return {"url": url, "seller": seller, "price": price, "title": title}


def test_positive():
    a = card("https://x.com/1", "Ann", "$2,000")
    b = card("https://x.com/2", "Bob", "$2,050")
    assert tag_same_price_pairs([a, b]) == 2
    assert a["same_price_pair"] and b["same_price_pair"]


def test_different_seller_required():
    a = card("https://x.com/1", "Ann", "$2,000")
    b = card("https://x.com/2", "Ann", "$2,000")
    c = card("https://x.com/3", "", "$2,000")
    d = card("https://x.com/1", "Bob", "$2,000")  # same url as a
    tag_same_price_pairs([a, b, c])
    assert not a["same_price_pair"] and not b["same_price_pair"] and not c["same_price_pair"]
    tag_same_price_pairs([a, d])
    assert not a["same_price_pair"] and not d["same_price_pair"]


def test_over_five_percent():
    a = card("https://x.com/1", "Ann", "$2,000")
    b = card("https://x.com/2", "Bob", "$2,200")
    tag_same_price_pairs([a, b])
    assert not a["same_price_pair"] and not b["same_price_pair"]


def test_no_price_or_other_model():
    a = card("https://x.com/1", "Ann", "")
    b = card("https://x.com/2", "Bob", "$2,000")
    c = card("https://x.com/3", "Cy", "$2,000", title="Sennheiser MD 421 microphone")
    tag_same_price_pairs([a, b, c])
    assert not a["same_price_pair"] and not b["same_price_pair"] and not c["same_price_pair"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("all passed")
