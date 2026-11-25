from datetime import datetime, timedelta, timezone

import dashboard
from scrapers import cut_streak

H = {"X-GearScout-Test": "1"}


def iso(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def main():
    hist = {"twice": [(iso(9), 700), (iso(5), 600), (iso(1), 500)],
            "once": [(iso(9), 600), (iso(1), 500)],
            "flat": [(iso(9), 500), (iso(1), 500)]}
    ls = [{"global_id": "twice"}, {"global_id": "once"}, {"global_id": "flat"}]
    n = sum(1 for l in ls if cut_streak.count_cuts(hist.get(l["global_id"], [])) >= 2)
    assert n == 1, n
    print("OK pure count", n)

    import scrapers.store as store
    real = store.price_history_for
    store.price_history_for = lambda g: hist
    try:
        assert dashboard._deals_cut_count(ls) == 1
        assert dashboard._deals_cut_count([]) == 0
        assert dashboard._deals_cut_count(None) == 0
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
