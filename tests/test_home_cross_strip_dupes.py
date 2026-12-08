"""Home: one ad shows in only one strip (loose cards, '+N more' stack rows, Check these).
Run: python tests/test_home_cross_strip_dupes.py  (inside the dashboard container or any env with the repo)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.reposts import drop_dupes_final


def ad(url, title="Universal Audio Apollo Twin X Duo", price="$600"):
    return {"url": url, "title": title, "price": price}


def test_loose_card_beats_check_strip():
    a = ad("https://reverb.com/item/1-apollo")
    out = drop_dupes_final({"new": [a], "check": [dict(a), ad("https://x.com/2", "Neve 1073 preamp", "$900")]})
    assert [l["url"] for l in out["new"]] == [a["url"]]
    assert [l["url"] for l in out["check"]] == ["https://x.com/2"]


def test_stack_row_dropped_when_loose_card_exists():
    a = ad("https://ebay.com/itm/1")
    stack = {"model": "apollo", "rows": [dict(a), ad("https://ebay.com/itm/2", "Apollo Twin X Quad", "$700")]}
    out = drop_dupes_final({"new": [a], "new_stacks": [stack]})
    assert [r["url"] for r in out["new_stacks"][0]["rows"]] == ["https://ebay.com/itm/2"]


def test_empty_stack_disappears_and_later_strip_loses_repeat():
    a = ad("https://ebay.com/itm/1")
    out = drop_dupes_final({"new": [a], "new_stacks": [{"model": "m", "rows": [dict(a)]}],
                            "local": [dict(a)], "your_makers": [dict(a)]})
    assert out["new_stacks"] == [] and out["local"] == [] and out["your_makers"] == []


def test_same_title_and_price_on_other_link_counts_as_same_ad():
    out = drop_dupes_final({"new": [ad("https://a.com/1")], "hot": [ad("https://b.com/9")]})
    assert out["hot"] == []


def test_different_ads_untouched_and_input_not_mutated():
    ctx = {"new": [ad("https://a.com/1")], "hot": [ad("https://a.com/2", "Neve 1073", "$1,500")]}
    out = drop_dupes_final(ctx)
    assert len(out["new"]) == 1 and len(out["hot"]) == 1 and len(ctx["hot"]) == 1


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
