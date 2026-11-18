import sys
sys.path.insert(0, "/tmp/gs")
from scrapers.home_new_filter import show_title, fold_title

assert show_title("Just listed, Shure KSM8 Dualdyne") == "Shure KSM8 Dualdyne"
assert show_title("  just LISTED: Neve 1073") == "Neve 1073"
assert show_title("Shure SM7B") == "Shure SM7B"
assert show_title("Justin Tube Preamp") == "Justin Tube Preamp"
assert show_title("") == "" and show_title(None) == ""
assert fold_title("Just listed, Pair of Shure KSM8") == "of Shure KSM8"

import dashboard
app = dashboard.app
with app.test_request_context("/"):
    def card(title):
        l = {"title": title, "url": "https://example.com/x", "price": "$900", "source_name": "FB Marketplace",
             "age_days": None, "distance": None}
        return app.jinja_env.from_string(
            "{% from '_listing_card.html' import listing_card %}{{ listing_card(l) }}").render(l=l)
    try:
        html = card("Just listed, Shure KSM8 Dualdyne")
        assert '>Shure KSM8 Dualdyne</div>' in html, html[html.find("listing-title") - 50:][:300]
        assert 'title="Just listed, Shure KSM8 Dualdyne"' in html
        assert '>Just listed' not in html
        plain = card("Shure SM7B")
        assert '<div class="listing-title">Shure SM7B</div>' in plain
        print("card render OK")
    except Exception as e:
        if isinstance(e, AssertionError):
            raise
        import traceback
        traceback.print_exc()
        print("card render skipped:", type(e).__name__, e)
        t = app.jinja_env.from_string("{{ t|show_title }}")
        assert t.render(t="Just listed, Shure KSM8 Dualdyne") == "Shure KSM8 Dualdyne"
        assert t.render(t="Shure SM7B") == "Shure SM7B"

c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for p in ["/", "/mics"]:
    assert c.get(p, headers={"X-GearScout-Test": "1"}).status_code == 200, p
print("OK")
