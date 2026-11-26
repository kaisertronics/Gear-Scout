import dashboard
from scrapers import verdict_page
from scrapers.store import _conn

H = {"X-GearScout-Test": "1"}
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True

# unit: unknown / empty ids
assert verdict_page.load_listing("") is None
assert verdict_page.load_listing("bogus-id-xyz") is None
assert verdict_page.build(None) == {}

# unit: build from a fake ad (no database needed)
fake = {"title": "Neve 1073 preamp", "price": "1200", "url": "https://example.com/ad/1",
        "description": "Great shape, zelle only", "source_name": "Craigslist", "seller": "Bob"}
vd = verdict_page.build(fake)
assert vd["title"] == "Neve 1073 preamp"
assert vd["url"] == "https://example.com/ad/1"
assert vd["price_text"] == "$1,200"
assert any("Zelle" in f for f in vd["scam_flags"]), vd["scam_flags"]
assert vd["offer"] and vd["offer"]["amount"] > 0 and "Neve" in vd["offer"]["msg"]

# pages
for url in ("/verdict", "/verdict?id=bogus"):
    r = c.get(url, headers=H)
    assert r.status_code == 200, (url, r.status_code)
    assert "isn't in Gear Scout" in r.get_data(as_text=True), url
print("not-found pages ok")

with _conn() as conn:
    row = conn.execute("SELECT global_id FROM seen WHERE url IS NOT NULL AND title IS NOT NULL ORDER BY first_seen DESC LIMIT 1").fetchone()
if row:
    r = c.get("/verdict", query_string={"id": row[0]}, headers=H)
    t = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Open ad" in t and "Scam signs" in t
    print("real id ok")
else:
    print("no stored listings to test with")
print("ALL OK")
