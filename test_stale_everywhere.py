"""Sold, vanished and long-unseen ads stay off every ad page (shared browse rule in
scrapers/freshness.py); ?stale=1 on Search shows the older ones."""
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scrapers import freshness as F
from scrapers import store
from scrapers.base import Listing

store.DB_PATH = Path(tempfile.mkdtemp()) / "t.db"
NOW = datetime.now(timezone.utc)


def ago(**kw):
    return (NOW - timedelta(**kw)).isoformat()


def add(tag, source="Reverb — All Used", fav=0, **cols):
    url = f"https://reverb.com/item/{tag}" if source.startswith("Reverb") else f"https://example.com/{tag}"
    store.mark_seen(Listing(source_name=source, title=f"Neumann U87 {tag}", url=url, price="$900",
                            listing_id=tag, description="vintage neumann u87 mic"))
    base = {"first_seen": ago(days=20), "last_seen": ago(days=20), "favorite": fav}
    base.update(cols)
    with store._conn() as c:
        c.execute(f"UPDATE seen SET {', '.join(k + ' = ?' for k in base)} WHERE url = ?", (*base.values(), url))
        c.commit()
    return url


FRESH = add("fresh", first_seen=ago(days=9), last_seen=ago(hours=3))
SOLD = add("sold", first_seen=ago(days=2), last_seen=ago(hours=3), sold=1)
GONE = add("gone5", first_seen=ago(days=9), last_seen=ago(days=5))
OLD = add("old40", source="Shop — Used", first_seen=ago(days=60), last_seen=ago(days=40))
SHOP = add("shop5", source="Shop — Used", first_seen=ago(days=9), last_seen=ago(days=5))  # shops aren't re-scanned each sweep
FAV_GONE = add("favgone", fav=1, first_seen=ago(days=9), last_seen=ago(days=5))
FAV_OK = add("favok", fav=1, first_seen=ago(days=9), last_seen=ago(hours=5))


def test_rule():
    r = lambda **kw: F.why_unbrowsable(dict({"source_name": "Reverb — All Used", "first_seen": ago(days=1),
                                             "last_seen": ago(hours=1)}, **kw), NOW)
    assert r() == ""
    assert r(sold=1) and r(pending=1)
    assert r(last_seen=ago(hours=80), first_seen=ago(days=9))  # re-scanned site, 72 h
    assert r(last_seen=ago(hours=80), confirmed_live_at=ago(hours=2)) == ""  # a sold check saw it live
    assert F.why_unbrowsable({"source_name": "Alto Music", "first_seen": ago(days=9), "last_seen": ago(days=5)}, NOW) == ""
    assert F.why_unbrowsable({"source_name": "Alto Music", "first_seen": ago(days=60), "last_seen": ago(days=31)}, NOW)
    assert r(last_seen=None, first_seen=ago(days=9))  # never re-seen: judged by first_seen


def test_urls_and_context():
    bad = F.browse_stale_urls([FRESH, SOLD, GONE, OLD, SHOP])
    assert set(bad) == {SOLD, GONE, OLD}
    ctx = {"groups": [("Reverb", [{"url": SOLD, "title": "a"}]), ("Shop", [{"url": FRESH, "title": "b"}])],
           "rows": [{"url": GONE, "title": "c", "rows": [{"url": FRESH, "title": "d"}]}], "n": 3}
    out = F.filter_context(ctx, bad)
    assert out["groups"] == [("Shop", [{"url": FRESH, "title": "b"}])] and out["rows"] == [] and out["n"] == 3
    assert F.keep_browsable([{"url": u} for u in (FRESH, SOLD, GONE)]) == [{"url": FRESH}]


def urls_on(page, **q):
    import dashboard
    c = dashboard.app.test_client()
    html = c.get(page, query_string=q, headers={"X-GearScout-Test": "1"}).get_data(as_text=True)
    return {u for u in (FRESH, SOLD, GONE, OLD, SHOP, FAV_GONE, FAV_OK) if u in html}


def test_search():
    assert urls_on("/search", q="u87") == {FRESH, SHOP, FAV_OK}
    assert urls_on("/search", q="u87", stale="1") == {FRESH, SHOP, FAV_OK, GONE, OLD, FAV_GONE}


def test_favorites():
    assert urls_on("/favorites") == {FAV_OK}
    assert urls_on("/favorites", stale="1") == {FAV_OK, FAV_GONE}


def test_mics_and_source_pages():
    import dashboard
    seen = {}
    dashboard._flask_render_template = lambda name, **ctx: seen.setdefault(name, ctx) and ""
    items = [{"url": u, "title": "t"} for u in (FRESH, SOLD, GONE, OLD, SHOP)]
    with dashboard.app.test_request_context("/"):
        for page, ctx in (("mics.html", {"rows": items}), ("feed_all.html", {"new": items[:3], "older": items[3:]}),
                          ("deals.html", {"trusted": items})):
            dashboard.render_template(page, **ctx)
    assert [x["url"] for x in seen["mics.html"]["rows"]] == [FRESH, SHOP]
    assert [x["url"] for x in seen["feed_all.html"]["new"] + seen["feed_all.html"]["older"]] == [FRESH, SHOP]
    with dashboard.app.test_request_context("/mics?stale=1"):
        dashboard.render_template("mics.html", rows=items)
    assert len(seen["mics.html"]["rows"]) == 2  # setdefault kept the first call; check the opt-out separately
    got = {}
    dashboard._flask_render_template = lambda name, **ctx: got.update(ctx) or ""
    with dashboard.app.test_request_context("/mics?stale=1"):
        dashboard.render_template("mics.html", rows=items)
    assert len(got["rows"]) == 5
    with dashboard.app.test_request_context("/flips"):  # your own purchases are never filtered
        dashboard.render_template("flips.html", items=items)
    assert len(got["items"]) == 5


def test_expire_and_backlog_safety():
    from scrapers import sold_check as S
    stale = add("expire8", source="Craigslist — Test", first_seen=ago(days=20), last_seen=ago(days=8))
    keep_fav = add("expirefav", source="Craigslist — Test", fav=1, first_seen=ago(days=20), last_seen=ago(days=8))
    add("cl_fresh", source="Craigslist — Test", first_seen=ago(days=1), last_seen=ago(hours=2))  # the site is being scanned
    rv = add("expirereverb", first_seen=ago(days=20), last_seen=ago(days=8))  # Reverb is verified by API, not expired
    shop = add("expireshop", source="Shop — Used", first_seen=ago(days=20), last_seen=ago(days=8))
    never = add("neverre", source="Craigslist — Test", first_seen=ago(days=20), last_seen=None)  # never re-seen: unknown
    n = S.expire_unseen()
    with store._conn() as c:
        assert c.execute("SELECT sold FROM seen WHERE url = ?", (never,)).fetchone()[0] == 0
    with store._conn() as c:
        st = dict(c.execute("SELECT url, sold FROM seen WHERE url IN (?,?,?)", (stale, keep_fav, shop)).fetchall())
    assert n >= 1 and st[stale] == 1 and st[keep_fav] == 0 and st[shop] == 0
    with store._conn() as c:
        assert c.execute("SELECT sold FROM seen WHERE url = ?", (rv,)).fetchone()[0] == 0
    # one site paused (nothing seen in days): its ads are left alone
    with store._conn() as c:
        c.execute("UPDATE seen SET last_seen = ?, first_seen = ? WHERE source_name = 'Craigslist — Test'",
                  (ago(days=10), ago(days=12)))
        c.execute("UPDATE seen SET sold = 0")
        c.commit()
    assert S.expire_unseen() == 0
    # a page that couldn't be read never marks anything sold
    S.check_url = lambda u: None
    with store._conn() as c:
        c.execute("UPDATE seen SET last_seen = ?, sold = 0", (ago(days=3),))
        c.commit()
    out = S.run_backlog_check(50, 50)
    with store._conn() as c:
        assert c.execute("SELECT COUNT(*) FROM seen WHERE sold = 1").fetchone()[0] == 0
    assert out["checked"] > 0 and out["sold"] == 0
    # ...but a real "gone" answer does
    S.check_url = lambda u: True
    with store._conn() as c:
        c.execute("UPDATE seen SET sold_checked_at = NULL")
        c.commit()
    assert S.run_backlog_check(5, 5)["sold"] > 0


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
