"""🚫 Gone: the owner's one-tap 'this ad was removed' report. Marks the ad sold (sticky across
re-scans), hides it through the shared browse rule, restores on request, touches no other ad."""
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


def add(tag, source="Reverb — All Used"):
    url = f"https://example.com/{tag}"
    l = Listing(source_name=source, title=f"Neumann U87 {tag}", url=url, price="$900", listing_id=tag,
                description="vintage neumann u87 mic")
    store.mark_seen(l)
    with store._conn() as c:
        c.execute("UPDATE seen SET first_seen = ?, last_seen = ?, confirmed_live_at = ? WHERE url = ?",
                  (ago(days=2), ago(hours=1), ago(hours=1), url))
        c.commit()
    return l


def gid(l):
    with store._conn() as c:
        return c.execute("SELECT global_id FROM seen WHERE url = ?", (l.url,)).fetchone()[0]


def sold(url):
    with store._conn() as c:
        return c.execute("SELECT sold FROM seen WHERE url = ?", (url,)).fetchone()[0]


a, b = add("a"), add("b")
assert not F.browse_stale_urls([a.url, b.url]), "fresh ads are browsable"

# route-level: marks sold, records the report
import dashboard
client = dashboard.app.test_client()
r = client.post("/listing/gone", data={"global_id": gid(a)})
assert r.status_code == 200 and r.get_json()["url"] == a.url
assert sold(a.url) == 1 and sold(b.url) == 0, "only the reported ad changes"
assert client.post("/listing/gone", data={"global_id": "nope"}).status_code == 404

# the card hides at render time (cached pages included)
bad = F.browse_stale_urls([a.url, b.url])
assert a.url in bad and b.url not in bad

# a re-scan that still shows the ad does not bring it back
store.mark_seen(a)
assert sold(a.url) == 1, "owner report is sticky"

# report is counted for Health
g = store.gone_report(7)
assert g["total"] == 1 and g["rows"][0]["source"] == "Reverb — All Used" and g["rows"][0]["live72"] == 1

# restore works and the report stops counting
r = client.post("/listing/gone_restore", data={"url": a.url}, headers={"X-Requested-With": "fetch"})
assert r.get_json()["ok"] is True
assert sold(a.url) == 0 and not F.browse_stale_urls([a.url])
assert store.gone_report(7)["total"] == 0
store.mark_seen(a)
assert sold(a.url) == 0
assert client.post("/listing/gone_restore", data={"url": a.url}, headers={"X-Requested-With": "fetch"}).get_json()["ok"] is False

# three live-looking reports from one source flag it
for t in "cde":
    x = add(t)
    store.report_gone(gid(x))
assert store.gone_report(7)["rows"][0]["lying"] is True
print("test_report_gone OK")
