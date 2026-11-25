import dashboard
from scrapers.meetup_bands import sort_most_cuts

H = {"X-GearScout-Test": "1"}


def client():
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    return c


def main():
    c = client()
    for url in ("/meetup?sort=cuts", "/meetup?sort=delivered", "/meetup"):
        r = c.get(url, headers=H)
        assert r.status_code == 200, (url, r.status_code)
        print("OK 200", url)
    html = c.get("/meetup?sort=cuts", headers=H).get_data(as_text=True)
    if "No fresh local ads" not in html:
        assert "Showing most price cuts first" in html
        assert "Cheapest delivered first" in html
        print("OK both links present")
    else:
        print("OK no local ads here (no crash)")

    bands = [{"key": "near", "label": "x", "items": [
        {"url": "a", "n": 0}, {"url": "b", "n": 3}, {"url": "c", "n": 0}, {"url": "d", "n": 1},
        {"url": "e", "n": 3}]}]
    out = sort_most_cuts(bands, lambda l: l["n"])
    ids = [l["url"] for l in out[0]["items"]]
    assert ids == ["b", "e", "d", "a", "c"], ids
    assert bands[0]["items"][0]["url"] == "a"  # input untouched
    assert sort_most_cuts(None, None) == []
    boom = sort_most_cuts(bands, lambda l: 1 / 0)
    assert [l["url"] for l in boom[0]["items"]] == ["a", "b", "c", "d", "e"]
    print("OK ordering", ids)


main()
print("ALL PASSED")
