"""Tests for scrapers/alert_email_parser.py (build_next 314, slice 1). No network, no mailbox."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from scrapers.alert_email_parser import parse_alert_email, filter_listings
except ImportError:  # container test copy: module sits next to this file
    from alert_email_parser import parse_alert_email, filter_listings

GC = """<html><head><style>.x{color:red}</style></head><body>
<p>New matches for your saved search: Neve preamp</p>
<table><tr><td><a href="https://www.guitarcenter.com/Used/Neve-1073-DPA-Preamp.gc?cid=1#top">
  <img src="https://img.gc.com/a.jpg"> Used Neve 1073 DPA Dual Preamp</a>
  <div>Was $2,499.00</div><div>$1,899.99</div></td></tr>
<tr><td><a href="https://www.guitarcenter.com/Used/Warm-WA-273-EQ.gc">Used Warm Audio WA273-EQ</a>
  <div>$549.00</div></td></tr>
<tr><td><a href="https://www.guitarcenter.com/Used/Warm-WA-273-EQ.gc">Used Warm Audio WA273-EQ</a>
  <div>$549.00</div></td></tr>
<tr><td><a href="https://www.guitarcenter.com/Used/NoPrice.gc">Used Mystery Rack Unit</a></td></tr>
<tr><td><a href="https://www.guitarcenter.com/unsubscribe?u=1">Unsubscribe</a>
<a href="mailto:help@guitarcenter.com">$5 Contact us today</a></td></tr></table></body></html>"""

SW = """<html><body>
<div>Sweetwater Used Gear Alert</div>
<div>Universal Audio 610-B Tube Preamp</div><div>$1,299.00</div>
<a href="https://www.sweetwater.com/store/detail/UA610B-used">View Item</a>
<div>API 512c Mic Preamp</div><div>Sale $899</div>
<a href="https://www.sweetwater.com/store/detail/API512C-used?x=1">Shop now</a>
<a href="javascript:void(0)">Shop now</a>
</body></html>"""

AUCTION = """New lots matching "microphone"

Neumann U 87 Ai Large Diaphragm Condenser Microphone
Current bid: $1,450
https://www.liveauctioneers.com/item/123456789_neumann-u-87

Vintage Shure SM7B with case
Starting bid $200.00
https://www.liveauctioneers.com/item/123456790_shure-sm7b

Lot with no bid info
https://www.liveauctioneers.com/item/123456791_other
"""

EBAY = """<a href="https://www.ebay.com/itm/555111">Focusrite ISA One Preamp</a> <b>$425.00</b>
<a href="ftp://bad.example/x">Bad Scheme Preamp</a> $10"""


def by_url(rows):
    return {r["url"]: r for r in rows}


def main():
    gc = parse_alert_email("New Used Gear matches", GC, "alerts@guitarcenter.com")
    assert len(gc) == 2, gc
    a = gc[0]
    assert a["title"] == "Used Neve 1073 DPA Dual Preamp", a["title"]
    assert a["price"] == "$1,899.99", a["price"]  # not the 'Was' price
    assert a["url"].endswith("cid=1") and "#" not in a["url"]
    assert a["source_name"] == "Alert email (Guitar Center)"
    assert gc[1]["price"] == "$549.00" and gc[1]["title"] == "Used Warm Audio WA273-EQ"
    print("GC ok:", [(r["title"], r["price"]) for r in gc])

    sw = parse_alert_email("Sweetwater alert", SW, "noreply@sweetwater.com")
    assert len(sw) == 2, sw
    assert sw[0]["title"] == "Universal Audio 610-B Tube Preamp" and sw[0]["price"] == "$1,299.00"
    assert sw[1]["title"] == "API 512c Mic Preamp" and sw[1]["price"] == "$899"
    assert all(r["source_name"] == "Alert email (Sweetwater)" for r in sw)
    print("SW ok:", [(r["title"], r["price"]) for r in sw])

    au = parse_alert_email("New lots", AUCTION, "alerts@liveauctioneers.com")
    assert len(au) == 2, au
    assert au[0]["title"].startswith("Neumann U 87") and au[0]["price"] == "$1,450"
    assert au[1]["price"] == "$200.00"
    assert au[0]["source_name"] == "Alert email (LiveAuctioneers)"
    assert au[0]["description"].startswith("Auction")
    print("Auction ok:", [(r["title"], r["price"]) for r in au])

    eb = parse_alert_email("New listing", EBAY, "ebay@ebay.com")
    assert len(eb) == 1 and eb[0]["price"] == "$425.00" and eb[0]["source_name"] == "Alert email (eBay)"
    assert eb[0]["posted_at"] is None

    # Empty / junk input never raises.
    assert parse_alert_email("", "", "") == []
    assert parse_alert_email(None, None, None) == []

    # Same shape as the other scrapers' Listing fields.
    for r in gc + sw + au + eb:
        for k in ("source_name", "title", "url", "price", "description"):
            assert r[k], (k, r)
        assert r["url"].startswith("http")

    kept = filter_listings(gc + sw + au + eb)
    assert isinstance(kept, list) and len(kept) <= len(gc + sw + au + eb)
    print("filter kept", len(kept), "of", len(gc + sw + au + eb))
    print("ALL OK")


if __name__ == "__main__":
    main()
