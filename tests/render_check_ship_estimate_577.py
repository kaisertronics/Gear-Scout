import dashboard

app = dashboard.app
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for p in ("/", "/deals", "/steals"):
    r = c.get(p, headers={"X-GearScout-Test": "1"})
    print(p, r.status_code, b"ship-estimate-tag" in r.data)

base = {"title": "Shure SM7B mic", "description": "will ship", "source_name": "Facebook Marketplace", "price": 300, "url": "http://x"}
with app.test_request_context("/"):
    for ship in (None, 12.0):
        l = dict(base)
        l["shipping"] = ship
        html = app.jinja_env.from_string(
            "{% set l = l %}{% if l.shipping is not number %}{% set sen = l|ship_estimate %}{% if sen %}<b>{{ sen }}</b>{% endif %}{% endif %}"
        ).render(l=l)
        print(ship, html)
