import dashboard as d
app = d.app
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for p in ("/", "/mics", "/deals", "/favorites", "/dashboard"):
    r = c.get(p, headers={"X-GearScout-Test": "1"})
    print(p, r.status_code, r.get_data(as_text=True).count("cl-expiry-tag"))
from flask import render_template_string as _rts
def render_template(name, l):
    return _rts("{% from '_listing_card.html' import listing_card %}{{ listing_card(l) }}", l=l)
l = {"source_name": "Craigslist — Seattle", "age_days": 5, "age_known": True, "title": "Test", "url": "http://x/y", "global_id": "t1", "price": 500}
with app.test_request_context("/"):
    try:
        h = render_template("_listing_card.html", l=l)
        print("synthetic tag:", "likely expires in 2 days" in h)
    except Exception as e:
        print("synthetic render err", repr(e)[:150])
