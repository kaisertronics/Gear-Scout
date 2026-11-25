import dashboard
from scrapers.meetup_bands import sort_cheapest_delivered

H = {"X-GearScout-Test": "1"}


def client():
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    return c


def main():
    c = client()
    for url in ("/meetup?sort=delivered", "/meetup"):
        r = c.get(url, headers=H)
        assert r.status_code == 200, (url, r.status_code)
        print("OK 200", url)
    # the plain page may be a saved copy from before this change; the sorted page is always built fresh
    html = c.get("/meetup?sort=delivered", headers=H).get_data(as_text=True)
    if "No fresh local ads" not in html:
        assert "Cheapest delivered first" in html or "Showing cheapest delivered first" in html
        print("OK sort link present")
    else:
        print("OK no local ads here, link hidden (no crash)")

    bands = [{"key": "near", "label": "x", "items": [
        {"url": "a", "price": "$500", "shipping": 150},
        {"url": "b", "price": "$600", "shipping": 0},
        {"url": "c", "price": None},
        {"url": "d", "price": "$550"},
    ]}]
    out = sort_cheapest_delivered(bands, lambda l: dashboard._delivered_unit(l)[0])
    ids = [l["url"] for l in out[0]["items"]]
    assert ids == ["d", "b", "a", "c"], ids
    assert [l["url"] for l in bands[0]["items"]][0] == "a"  # input untouched
    assert sort_cheapest_delivered(None, None) == []
    print("OK ordering", ids)


main()
print("ALL PASSED")
