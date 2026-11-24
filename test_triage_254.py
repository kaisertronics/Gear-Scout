import dashboard
import scrapers.triage as triage
from scrapers import freshness

H = {"X-GearScout-Test": "1"}


def client():
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    return c


def main():
    real_load, real_keep = triage._load, freshness.keep
    rows = [{"global_id": g, "first_seen": t} for g, t in
            (("old", "2026-11-20"), ("new", "2026-11-24"), ("mid", "2026-11-22"), ("stale", "2026-11-25"))]
    triage._load = lambda limit=300: [dict(r) for r in rows]
    try:
        # freshness drops "stale"
        freshness.keep = lambda items: [i for i in items if i["global_id"] != "stale"]
        assert triage.next_ad([], None)["global_id"] == "new"
        assert triage.next_ad(["new"], None)["global_id"] == "mid"
        assert triage.next_ad(["new", "mid"], None)["global_id"] == "old"
        assert triage.next_ad(["new", "mid", "old"], None) is None
        print("OK ordering + skip + freshness")
        # junk filter applies
        f = lambda items: [i for i in items if i["global_id"] != "new"]
        assert triage.next_ad([], f)["global_id"] == "mid"
        print("OK junk filter")
        # nothing passes freshness -> None, never bypassed
        freshness.keep = lambda items: []
        assert triage.next_ad([], None) is None
        print("OK freshness never bypassed")
    finally:
        triage._load, freshness.keep = real_load, real_keep

    c = client()
    for url in ("/triage", "/triage?skip=a,b", "/", "/mics", "/deals", "/favorites"):
        r = c.get(url, headers=H)
        assert r.status_code == 200, (url, r.status_code)
        print("OK 200", url)


main()
