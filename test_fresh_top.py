"""Fresh top of the pages: sold ads dropped at show time, 4 s budget, newest-first New
sections, 15-minute check cache. Run inside the dashboard container:
  docker cp . gear-scout-dashboard:/tmp/gs && docker exec -w /tmp/gs gear-scout-dashboard python test_fresh_top.py"""
import threading
import time
from datetime import datetime, timedelta, timezone

from scrapers import live_check as lc

REV = "https://reverb.com/item/%d-x"
recorded = []
lc._recently_checked = lambda urls: set()
lc._save = lambda: None
import scrapers.sold_check as sc
sc._record = lambda url, gone: recorded.append((url, gone))


def reset():
    lc._mem.clear(); lc._inflight.clear(); lc._loaded[0] = True; recorded.clear()


def test_sold_dropped():
    reset()
    calls = []
    def checker(u):
        calls.append(u); return u.endswith("1-x")
    gone = lc.screen([REV % 1, REV % 2, "https://www.facebook.com/marketplace/item/9"], checker=checker)
    assert gone == {REV % 1}, gone
    assert len(calls) == 2  # Facebook is never checked
    assert (REV % 1, True) in recorded and (REV % 2, False) in recorded


def test_cache_reuse():
    reset()
    calls = []
    def checker(u):
        calls.append(u); return u.endswith("1-x")
    lc.screen([REV % 1, REV % 2], checker=checker)
    n = len(calls)
    gone = lc.screen([REV % 1, REV % 2], checker=checker)
    assert len(calls) == n and gone == {REV % 1}
    # 15 minutes later the answer is stale and asked again
    for u in list(lc._mem):
        t, v = lc._mem[u]; lc._mem[u] = (t - 1000, v)
    lc.screen([REV % 2], checker=checker)
    assert len(calls) == n + 1


def test_cap():
    reset()
    calls = []
    lc.screen([REV % i for i in range(300)], cap=120, first=1000, checker=lambda u: calls.append(u) or False)
    assert len(calls) == 120


def test_budget_and_late():
    reset()
    late = threading.Event()
    def slow(u):
        time.sleep(1.5); return True
    t = time.time()
    gone = lc.screen([REV % 7], budget=0.3, on_late=late.set, checker=slow)
    assert time.time() - t < 1.0 and gone == set()      # page not held up
    assert late.wait(4)                                   # background finished and told the page cache
    assert lc.screen([REV % 7], checker=slow) == {REV % 7}  # next view drops it with no wait


def test_only_top_awaited():
    reset()
    def slow(u):
        time.sleep(1.0); return u.endswith("1-x")
    t = time.time()
    lc.screen([REV % i for i in range(1, 6)], first=2, budget=3, checker=slow)
    assert time.time() - t < 2.5   # waited for the first two, not the whole list


def test_newest_first():
    import dashboard as d
    now = datetime.now(timezone.utc)
    def iso(h): return (now - timedelta(hours=h)).isoformat()
    items = [{"url": "a", "posted_at": iso(30), "first_seen": iso(1)},   # posted 1d ago, found just now
             {"url": "b", "first_seen": iso(2)},
             {"url": "c", "posted_at": iso(0.5), "first_seen": iso(0.4)},
             {"url": "d", "posted_at": iso(10), "first_seen": iso(9)}]
    out = d._newest_first({"new_items": items}, "new_items")["new_items"]
    assert [x["url"] for x in out] == ["c", "b", "d", "a"], out


def test_pages_render():
    import dashboard as d
    with d.app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
        from flask import session
        session["authenticated"] = True
        html = d._home_page()
    assert "Newest ad found" in html
    c = d.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/dashboard", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200 and b"Newest ad found" in r.data


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
