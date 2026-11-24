import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scrapers import brand_mute

# Counting logic
rows = brand_mute.build_rows({"Neve": 30, "API": 20, "SSL": 19, "Shure": 50, "Empty": 0},
                             {"Shure": 2})
assert [r["brand"] for r in rows] == ["Neve", "API"], rows
assert rows[0] == {"brand": "Neve", "hidden": 30, "starred": 0}

# report() with monkeypatched sources, cached
import scrapers.hidden_brands as hb
hb.hidden_brand_counts = lambda: {"Neve": 25, "Shure": 40}
brand_mute.starred_brand_counts = lambda: {"Shure": 1}
brand_mute._cache.update(at=0.0, rows=[])
assert brand_mute.report() == [{"brand": "Neve", "hidden": 25, "starred": 0}]
hb.hidden_brand_counts = lambda: {}
assert len(brand_mute.report()) == 1  # cached
print("counting ok")

# Page
import dashboard
client = dashboard.app.test_client()
with client.session_transaction() as s:
    s["authenticated"] = True
r = client.get("/quiet-brands", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200, r.status_code
body = r.get_data(as_text=True)
assert "Brands you usually skip" in body and "Nothing is hidden automatically" in body
assert "Neve" in body
print("page ok")
