"""One eBay ad found by two search terms (links differ only after the ?) is one ad."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scrapers.store import same_ad_key

A = "https://www.ebay.com/itm/900143680933?_skw=api+550&hash=item14fa1b2c3d:g:abc"
B = "https://www.ebay.com/itm/900143680933?_skw=API+512c&hash=item14fa1b2c3d:g:xyz"
C = "https://www.ebay.com/itm/900143680934?_skw=api+550"


def test_same_ebay_item_same_key():
    assert same_ad_key(A) == same_ad_key(B)


def test_different_item_different_key():
    assert same_ad_key(A) != same_ad_key(C)


def test_other_sites_unchanged():
    assert same_ad_key("https://www.facebook.com/marketplace/item/123/?ref=x") == "facebook.com/marketplace/item/123"
    assert same_ad_key("") == ""


def test_desk_shelf_shows_ad_once():
    from datetime import datetime, timezone
    from scrapers import desk_shelf
    now = datetime.now(timezone.utc).isoformat()
    t = ":[LN-] API AUDIO TCS Channel Strip / 512C Preamp / 527 Compressor / 550A EQ"
    rows = [{"title": t, "url": u, "price": "$2,499.99", "first_seen": now, "posted_at": now,
             "source_name": "eBay — Pro Audio"} for u in (A, B)]
    assert len(desk_shelf.pick(rows)) <= 1


if __name__ == "__main__":
    test_desk_shelf_shows_ad_once()
    test_same_ebay_item_same_key()
    test_different_item_different_key()
    test_other_sites_unchanged()
    print("ok")
