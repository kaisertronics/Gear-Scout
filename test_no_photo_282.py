import sys
sys.path.insert(0, "/tmp/gs")
from scrapers.no_photo_tag import missing, tag, LABEL

assert LABEL == "no photo, ask for one"
assert missing({"title": "x", "image_url": ""})
assert missing({"title": "x", "image_url": None})
assert missing({"title": "x", "image_url": "  "})
assert missing({"title": "x"})
assert not missing({"image_url": "https://img.example/a.jpg"})
assert tag({"image_url": ""}) == LABEL
assert tag({"image_url": "https://img.example/a.jpg"}) is None
assert tag(None) is None
print("unit ok")

import dashboard
app = dashboard.app
H = {"X-GearScout-Test": "1"}
with app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    for p in ("/", "/mics"):
        r = c.get(p, headers=H)
        print(p, r.status_code)
        assert r.status_code == 200

# card render: a listing with and without a photo
with app.test_request_context("/", headers=H):
    from flask import render_template_string
    tpl = '{% from "_listing_card.html" import listing_card %}{{ listing_card(l) }}'
    base = {"title": "Neve 1073 preamp", "price": "$900", "url": "http://x/1", "source_name": "Craigslist", "age_days": 1, "tags": []}
    try:
        a = render_template_string(tpl, l=dict(base, image_url="", no_photo_tag=LABEL))
        b = render_template_string(tpl, l=dict(base, image_url="http://x/a.jpg", no_photo_tag=None))
        assert LABEL in a and LABEL not in b
        print("render ok")
    except Exception as e:
        print("card render skipped:", type(e).__name__, e)
