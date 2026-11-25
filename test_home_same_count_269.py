from datetime import datetime, timedelta, timezone

import dashboard
from scrapers import same_price

H = {"X-GearScout-Test": "1"}


def iso(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def main():
    hist = {"old": [(iso(15), 500), (iso(1), 500)], "new": [(iso(1), 500)],
            "cut": [(iso(15), 600), (iso(1), 500)]}
    ls = [{"global_id": "new", "first_seen": iso(1)},
          {"global_id": "cut", "first_seen": iso(15)},
          {"global_id": "old", "first_seen": iso(15)}]
    n = sum(1 for l in ls if same_price.label(hist.get(l["global_id"], []), l.get("first_seen")))
    assert n == 1, n
    print("OK pure count", n)

    import scrapers.store as store
    real = store.price_history_for
    store.price_history_for = lambda g: hist
    try:
        assert dashboard._deals_same_count(ls) == 1
        assert dashboard._deals_same_count([]) == 0
        assert dashboard._deals_same_count(None) == 0
    finally:
        store.price_history_for = real
    print("OK helper")

    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/", headers=H)
    assert r.status_code == 200, r.status_code
    print("OK 200 /")


main()
print("ALL PASSED")
