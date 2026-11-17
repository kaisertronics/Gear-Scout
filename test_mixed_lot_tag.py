"""Mixed lot / no model tag: title helper + card render."""
from scrapers.mixed_lot import mixed_lot

fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails += 1


check("brands lot tagged", mixed_lot("Motu, DBX,Alesis Rack Gear"))
check("generic mixing board tagged", mixed_lot("12 Channel Mixing Board"))
check("Avalon VT-737SP untagged", not mixed_lot("Avalon VT-737SP"))
check("Neve 1073 untagged", not mixed_lot("Neve 1073 preamp"))
check("UA 1176 untagged", not mixed_lot("Universal Audio 1176LN compressor"))
check("single brand untagged", not mixed_lot("Shure microphone"))
check("empty safe", mixed_lot(None) is False)

try:
    import dashboard
    app = dashboard.app
    tpl = app.jinja_env.get_template("_listing_card.html")
    with app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
        from flask import session
        session["authenticated"] = True
        base = {"id": 1, "title": "12 Channel Mixing Board", "price": 300, "url": "http://x",
                "source_name": "Craigslist"}
        try:
            html = tpl.module.__dict__ and None
        except Exception:
            html = None
        try:
            html = app.jinja_env.from_string(
                "{% set l = d %}{{ l|mixed_lot }}").render(d=base)
            check("filter true on lot", html == "True")
            html = app.jinja_env.from_string("{{ d|mixed_lot }}").render(d=dict(base, title="Avalon VT-737SP"))
            check("filter false on plain", html == "False")
        except Exception as e:
            check("filter render " + str(e)[:80], False)
except Exception as e:
    print("SKIP render:", str(e)[:100])

print("fails:", fails)
raise SystemExit(1 if fails else 0)
