from datetime import datetime, timedelta, timezone

import dashboard
from scrapers import same_price

H = {"X-GearScout-Test": "1"}


def client():
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    return c


def iso(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def main():
    # same key the page uses: tagged ads first, then the usual "best" order
    hist = {"old": [(iso(15), 500), (iso(1), 500)], "new": [(iso(1), 500)],
            "cut": [(iso(15), 600), (iso(1), 500)]}
    ls = [{"global_id": "new", "first_seen": iso(1), "n": 1},
          {"global_id": "cut", "first_seen": iso(15), "n": 2},
          {"global_id": "old", "first_seen": iso(15), "n": 3}]
    best = lambda l: (0, l["n"])
    key = lambda l: (0 if same_price.label(hist.get(l["global_id"], []), l.get("first_seen")) else 1, *best(l))
    out = [l["global_id"] for l in sorted(ls, key=key)]
    assert out == ["old", "new", "cut"], out
    print("OK ordering", out)

    c = client()
    for url in ("/deals?sort=offer", "/deals?sort=cuts", "/deals"):
        r = c.get(url, headers=H)
        assert r.status_code == 200, (url, r.status_code)
        print("OK 200", url)
    html = c.get("/deals?sort=offer", headers=H).get_data(as_text=True)
    assert "Room to offer first" in html
    print("OK link present")


main()
print("ALL PASSED")
