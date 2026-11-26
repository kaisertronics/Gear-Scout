import sys
sys.path.insert(0, "/tmp/gs")
from scrapers import sold_star_live as S

# pure pick
ads = [
    {"key": "a", "title": "A cheap", "url": "u1", "price": 800.0, "source": "Craigslist"},
    {"key": "a", "title": "A mid", "url": "u2", "price": 900.0, "source": "eBay"},
    {"key": "b", "title": "B other", "url": "u3", "price": 100.0, "source": "eBay"},
    {"key": "a", "title": "A nopr", "url": "u4", "price": None, "source": "eBay"},
] + [{"key": "a", "title": "A%d" % i, "url": "x%d" % i, "price": 950.0 + i, "source": "Reverb"} for i in range(8)]
out = S.pick({"a"}, ads, lambda k: 1000.0)
assert len(out) == 5, out
assert out[0]["title"] == "A cheap" and out[0]["pct_under"] == 20, out[0]
assert all(o["title"] != "B other" for o in out)
assert S.pick(set(), ads, lambda k: 1000.0) == []
assert S.pick({"a"}, ads, lambda k: None)[0]["pct_under"] is None
print("pick ok")

# real DB, read-only
res = S.find()
print("live rows:", len(res))
assert len(res) <= 5

# page render
import dashboard
app = dashboard.app
with app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/starred-new", headers={"X-GearScout-Test": "1"})
    print("status", r.status_code)
    assert r.status_code == 200
    print("box shown:", b"same model live now" in r.data)
print("ALL OK")
