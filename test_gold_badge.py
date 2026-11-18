"""Gold maker badge: title matching, tag-only behaviour, and a real card render."""
from scrapers.gold_maker import gold_maker, tag_gold_maker

# Title matching
assert gold_maker("AudioScape 1073 preamp") == "AudioScape"
assert gold_maker("Audio Scape 500 series EQ") == "AudioScape"
assert gold_maker("Apollo Twin X") == ""
assert gold_maker("Apollo 76 compressor") == "Apollo"
assert gold_maker("Universal Audio Apollo Solo interface") == ""
assert gold_maker("Universal Audio Apollo x8 Thunderbolt") == ""
assert gold_maker("UA Apollo Twin") == ""
assert gold_maker("Neve 1073 preamp") == ""
assert gold_maker("Apollonia mic") == ""
assert gold_maker(None) == ""

# Tag only: same count, same order, originals untouched
items = [{"title": "AudioScape 1073 preamp", "price": 900},
         {"title": "Neve 1073", "price": 2000},
         {"title": "Apollo 76 compressor", "price": 600}]
out = tag_gold_maker(items)
assert [x["title"] for x in out] == [x["title"] for x in items]
assert [x.get("gold_maker") for x in out] == ["AudioScape", None, "Apollo"]
assert "gold_maker" not in items[0]
assert tag_gold_maker([]) == []

# Real render through the card macro
import dashboard
from flask import render_template_string

with dashboard.app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
    tpl = '{% from "_listing_card.html" import listing_card %}{{ listing_card(l) }}'
    base = {"title": "AudioScape 1073 preamp", "price": "$900", "url": "http://x/1", "source": "craigslist",
            "source_name": "Craigslist", "age_days": 1, "age_known": True}
    try:
        html = render_template_string(tpl, l=dict(base, gold_maker="AudioScape"))
        assert "Gold maker: AudioScape arrival" in html
        html2 = render_template_string(tpl, l=dict(base))
        assert "Gold maker" not in html2
    except Exception as e:
        print("card macro render needs more fields:", repr(e))
        raise

# Home page still loads
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200, r.status_code
print("OK gold badge tests passed; home status", r.status_code)
