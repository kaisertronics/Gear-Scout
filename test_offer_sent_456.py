"""Offer-sent prompt (item 456). Uses temp files only; sends nothing."""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone

d = tempfile.mkdtemp()
os.environ["OFFER_LOG_PATH"] = os.path.join(d, "offers.json")
os.environ["OFFER_OPENS_PATH"] = os.path.join(d, "offer_opens.json")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import offer_log as ol

U = "https://example.com/item/1"
assert ol.note_open(U, "Neve 1073", "Reverb", "bob", "$1,000", 850)
print("ok open noted")
assert not ol.note_open(U, "Neve 1073", "Reverb", "bob", "$1,000", 850)
print("ok second open ignored")
assert ol.pending_prompt() is None
print("ok not asked too soon")
later = datetime.now(timezone.utc) + timedelta(minutes=10)
p = ol.pending_prompt(later)
assert p and p["url"] == U
print("ok asked after a few minutes")
assert ol.pending_prompt(datetime.now(timezone.utc) + timedelta(days=9)) is None
print("ok stops asking after a week")
assert ol.answer_prompt(U, True)
assert not ol.answer_prompt(U, False)
print("ok answered once only")
assert ol.pending_prompt(later) is None
print("ok never asked again")
items = ol.load()
assert len(items) == 1 and items[0]["reply"] == "no_reply" and items[0]["offered"] == 850
print("ok Yes logged as awaiting reply in offer log")
U2 = "https://example.com/item/2"
ol.note_open(U2, "Other", "eBay", "", "500", 425)
assert ol.answer_prompt(U2, False)
assert len(ol.load()) == 1
print("ok No logs nothing")

import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/offers/prompt", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200 and r.get_json()["prompt"] is None
print("ok /offers/prompt route")
r = c.post("/offers/prompt/answer", data={"url": "nope", "sent": "1"})
assert r.status_code == 200 and r.get_json()["ok"] is False
print("ok answer route")
