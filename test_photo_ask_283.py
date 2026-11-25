import dashboard
from flask import render_template_string
from scrapers.no_photo_tag import ask_draft, tag

fails = 0


def check(name, ok):
    global fails
    print(("ok   " if ok else "FAIL ") + name)
    fails += 0 if ok else 1


nophoto = {"title": "Neve 1073 Preamp", "image_url": "", "price": "$900", "url": "https://example.com/a",
           "id": 1, "age_days": 1, "source": "craigslist", "cond_grade": None}
photo = dict(nophoto, image_url="https://example.com/p.jpg", url="https://example.com/b")

d = ask_draft(nophoto)
check("draft mentions title", bool(d) and "Neve 1073 Preamp" in d)
check("draft asks for photos", bool(d) and "photos" in d)
check("draft is short and plain", bool(d) and len(d) < 260 and d.count(".") <= 3)
check("no draft when photo present", ask_draft(photo) is None)
check("no draft for junk input", ask_draft(None) is None)

app = dashboard.app
with app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
    def render(l):
        try:
            return render_template_string('{% from "_listing_card.html" import listing_card %}{{ listing_card(lst) }}', lst=l)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return ""

    a = dict(nophoto, no_photo_tag=tag(nophoto), no_photo_ask=ask_draft(nophoto))
    b = dict(photo, no_photo_tag=tag(photo), no_photo_ask=ask_draft(photo))
    ha, hb = render(a), render(b)
    check("card renders (no photo)", len(ha) > 100)
    check("card shows ask box for no-photo", "Ask for photos" in ha and "Neve 1073 Preamp" in ha)
    check("card has no ask box when photo present", len(hb) > 100 and "Ask for photos" not in hb)

c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for p in ("/", "/mics", "/deals", "/steals", "/saved", "/health"):
    r = c.get(p, headers={"X-GearScout-Test": "1"})
    check("GET " + p + " = 200 (/steals redirects to Deals)", r.status_code == (302 if p == "/steals" else 200))

print("FAILS:", fails)
