import dashboard

app = dashboard.app


def card(l, show):
    with app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
        t = app.jinja_env.from_string(
            '{% from "_listing_card.html" import listing_card %}{{ listing_card(l, show) }}')
        return t.render(l=l, show=show)


base = {"title": "Test preamp", "url": "http://x/1", "global_id": "g1", "source_name": "eBay", "price": "$100",
        "age_days": 1, "age_known": True, "tags": ""}

assert "matched-chip" in card(dict(base, wanted=["ssl", "api"]), True)
assert "matched: ssl" in card(dict(base, wanted=["ssl"]), True)
assert "matched-chip" not in card(dict(base, wanted=[]), True)
assert "matched-chip" not in card(dict(base, wanted=["  "]), True)
assert "matched-chip" not in card(dict(base), True)
assert "matched-chip" not in card(dict(base, wanted=["ssl"]), False)  # other pages unchanged

c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
print("home status", r.status_code, "chips on page:", r.get_data(as_text=True).count("matched-chip"))
assert r.status_code == 200
print("OK")
