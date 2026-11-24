import dashboard
from datetime import datetime, timedelta, timezone
from scrapers.same_price import sort_room_to_offer_first

H = {"X-GearScout-Test": "1"}


def client():
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    return c


def main():
    c = client()
    for url in ("/favorites?sort=same", "/favorites"):
        r = c.get(url, headers=H)
        assert r.status_code == 200, (url, r.status_code)
        print("OK 200", url)
    html = c.get("/favorites", headers=H).get_data(as_text=True)
    if "Most price cuts first" in html:
        assert "Room to offer first" in html
        print("OK sort link present")
    else:
        print("OK no saved ads here, links hidden (no crash)")

    now = datetime.now(timezone.utc)
    old = (now - timedelta(days=20)).isoformat()
    new = (now - timedelta(days=1)).isoformat()
    hist = {"old": [(1, 100), (2, 100)], "new": [(1, 100)], "cut": [(1, 100), (2, 90)]}
    items = [
        {"global_id": "new", "first_seen": new},
        {"global_id": "cut", "first_seen": old},
        {"global_id": "old", "first_seen": old},
        {"global_id": "bad", "first_seen": "garbage"},
        {"first_seen": None},
    ]
    out = sort_room_to_offer_first(items, hist)
    ids = [l.get("global_id") for l in out]
    assert ids == ["old", "new", "cut", "bad", None], ids
    assert [l.get("global_id") for l in items][0] == "new"  # input untouched
    assert sort_room_to_offer_first(None, None) == []
    print("OK ordering", ids)


main()
print("ALL PASSED")
