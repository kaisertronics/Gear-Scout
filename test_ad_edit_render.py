import sys
sys.path.insert(0, "/tmp/gs")
import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
print("/", r.status_code)
with dashboard.app.test_request_context("/"):
    t = dashboard.app.jinja_env.from_string('{% from "_listing_card.html" import listing_card %}{{ listing_card(l) }}')
    out = t.render(l={"title": "Neve 1073", "price": "$800", "source_name": "Reverb", "global_id": "x", "favorite": 1, "age_days": 1, "age_known": True,
                      "edited_title": "Neve 1073 rack"}, request=None)
    print("note rendered", "Edited: title changed" in out)
