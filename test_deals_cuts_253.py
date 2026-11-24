import dashboard
from scrapers.cut_streak import count_cuts, sort_most_cuts_first
import scrapers.store as store

H = {"X-GearScout-Test": "1"}


def client():
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    return c


def main():
    c = client()
    for url in ("/deals?sort=cuts", "/deals", "/telex"):
        r = c.get(url, headers=H)
        assert r.status_code == 200, (url, r.status_code)
        print("OK 200", url)
    html = c.get("/deals", headers=H).get_data(as_text=True)
    assert "Most price cuts first" in html
    print("OK sort link present")

    # ordering on fake data, ties keep the existing order
    hist = {"a": [(1, 100), (2, 90), (3, 80)], "b": [(1, 100)], "c": [(1, 100), (2, 90)], "d": []}
    items = [{"global_id": g} for g in ("b", "d", "c", "a")]
    out = [l["global_id"] for l in sort_most_cuts_first(items, hist)]
    assert out == ["a", "c", "b", "d"], out
    assert count_cuts(hist["a"]) == 2
    print("OK ordering", out)

    # Telex card shows the Cut twice tag
    real = store.price_history_for
    dashboard._CUT_CACHE.clear()
    store.price_history_for = lambda ids: {i: [(1, 100), (2, 90), (3, 80)] for i in ids}
    try:
        with dashboard.app.test_request_context("/telex"):
            from flask import render_template_string
            t = render_template_string(
                '{% from "_listing_card.html" import listing_card %}{{ listing_card(l) }}',
                l={"global_id": "zz1", "title": "Test Pre", "price": "$500", "url": "http://x/y",
                   "site": "craigslist", "steal": {}, "comp": {}, "age_days": 1.0,
                   "source_name": "Craigslist", "description": "", "location": "Seattle", "distance": None})
        assert "Cut twice" in t, "tag missing"
        print("OK Cut twice tag renders on shared card used by telex")
    finally:
        store.price_history_for = real
        dashboard._CUT_CACHE.clear()


main()
print("ALL PASSED")
