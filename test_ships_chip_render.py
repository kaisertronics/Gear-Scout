import re
import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}

r = c.get("/", headers=H)
print("status", r.status_code)
assert r.status_code == 200
html = r.get_data(as_text=True)
if 'id="ships-chip"' not in html:
    # Home is served from a saved copy made before this change; render fresh once (slow, test only).
    print("saved copy is older; rendering fresh via /?ships=1")
    r = c.get("/?ships=1", headers=H)
    assert r.status_code == 200
    html = r.get_data(as_text=True)
assert 'id="ships-chip"' in html, "chip missing"
vals = re.findall(r'data-ship="(ships|pickup|unknown)"', html)
print("cards with data-ship:", len(vals), {v: vals.count(v) for v in set(vals)})
# Home may be a saved copy made before this change, so only require cards when any cards exist.
if "listing-card" in html:
    assert len(vals) > 0, "cards missing data-ship"
assert dashboard._card_ship({"ship_status": "pickup"}) == "pickup"
assert dashboard._card_ship({"title": "Neumann U87 will ship", "source_name": "Facebook Marketplace"}) == "ships"
assert dashboard._card_ship({"title": "mic", "source_name": "eBay"}) == "unknown"
print("OK")
