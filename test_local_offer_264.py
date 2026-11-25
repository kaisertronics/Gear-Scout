import dashboard
from scrapers.meetup_bands import sort_room_to_offer

H = {"X-GearScout-Test": "1"}


def client():
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    return c


def main():
    c = client()
    for url in ("/meetup?sort=offer", "/meetup?sort=cuts", "/meetup"):
        r = c.get(url, headers=H)
        assert r.status_code == 200, (url, r.status_code)
        print("OK 200", url)
    html = c.get("/meetup?sort=offer", headers=H).get_data(as_text=True)
    if "No fresh local ads" not in html:
        assert "unchanged price for 14+ days" in html
        assert "Most price cuts first" in html
        print("OK links present")
    else:
        print("OK no local ads here (no crash)")

    bands = [{"key": "near", "label": "x", "items": [
        {"url": "a", "f": 0}, {"url": "b", "f": 1}, {"url": "c", "f": 0}, {"url": "d", "f": "tag"},
        {"url": "e", "f": 1}]}]
    out = sort_room_to_offer(bands, lambda l: l["f"])
    ids = [l["url"] for l in out[0]["items"]]
    assert ids == ["b", "d", "e", "a", "c"], ids
    assert bands[0]["items"][0]["url"] == "a"  # input untouched
    assert out[0]["key"] == "near"
    assert sort_room_to_offer(None, None) == []
    boom = sort_room_to_offer(bands, lambda l: 1 / 0)
    assert [l["url"] for l in boom[0]["items"]] == ["a", "b", "c", "d", "e"]
    print("OK ordering", ids)


main()
print("ALL PASSED")
