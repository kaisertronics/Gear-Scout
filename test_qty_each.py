import dashboard
from scrapers.mixed_lot import quantity_count

assert quantity_count("4 Earthworks DM20") == 4
assert quantity_count("2 SM57") == 2
assert quantity_count("Earthworks DM20") is None
assert quantity_count("") is None
assert quantity_count(None) is None

f = dashboard._qty_each
assert f({"title": "4 Earthworks DM20", "price": 2000}) == "about $500 each"
assert f({"title": "3 SM57", "price": 1000}) == "about $333 each"
assert f({"title": "2 Neve 1073", "price": 7000}) == "about $3,500 each"
assert f({"title": "Earthworks DM20", "price": 2000}) is None
assert f({"title": "4 Earthworks DM20", "price": None}) is None
assert f({"title": "4 Earthworks DM20", "price": 0}) is None
assert f({"title": "4 Earthworks DM20", "price": -5}) is None
print("unit asserts ok")

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
bad = 0
for p in ("/", "/mics", "/deals"):
    r = c.get(p, headers={"X-GearScout-Test": "1"})
    print(p, r.status_code, "each-lines:", r.get_data(as_text=True).count(" each</div>"))
    bad += r.status_code != 200

with dashboard.app.test_request_context("/"):
    html = dashboard.app.jinja_env.from_string(
        "{% set qte = l|qty_each %}{% if qte %}<div>{{ qte }}</div>{% endif %}"
    ).render(l={"title": "4 Earthworks DM20", "price": 2000})
    assert "about $500 each" in html, html
print("BAD:", bad)
