from scrapers.reposts import collapse_cross_site

T = "Neumann TLM 103 large diaphragm condenser microphone"


def L(site, title, price):
    return {"url": "https://www.%s.com/x/%s%s" % (site, site, price), "title": title, "price": "$%s" % price}


def main():
    # match: cheapest kept, others linked, position of first appearance
    a, b, c = L("ebay", T, 800), L("reverb", T, 760), L("craigslist", "Other thing entirely here", 100)
    out = collapse_cross_site([a, c, b])
    assert len(out) == 2, out
    assert out[0]["url"] == b["url"] and out[1] is c
    assert [o["site"] for o in out[0]["other_links"]] == ["ebay"]
    assert "other_links" not in a
    # different model
    out = collapse_cross_site([L("ebay", T, 800), L("reverb", "Neumann U 87 ai large diaphragm condenser microphone", 800)])
    assert len(out) == 2 and not any(o.get("other_links") for o in out)
    # price > 10% apart
    out = collapse_cross_site([L("ebay", T, 1000), L("reverb", T, 800)])
    assert len(out) == 2 and not any(o.get("other_links") for o in out)
    # same site
    out = collapse_cross_site([L("ebay", T, 800), dict(L("ebay", T, 790), url="https://www.ebay.com/other")])
    assert len(out) == 2 and not any(o.get("other_links") for o in out)
    # unusable items untouched
    bad = [{"url": "https://www.ebay.com/a", "title": "x", "price": None}, {"title": T}, "junk"]
    assert collapse_cross_site(bad) == bad
    # error safety
    assert collapse_cross_site(None) is None
    print("OK")


main()
