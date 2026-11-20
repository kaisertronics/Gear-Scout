"""Item 177: the photo check's extra 'other gear visible' answer is saved and
shows as a tiny tag only when it names real gear. Fake Gemini, temp database."""
import json
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flask import render_template_string

from scrapers import assistant, deal_checks as D, store

tmp = os.path.join(tempfile.mkdtemp(), "t.db")
store._conn = lambda: sqlite3.connect(tmp)
assistant._photo = lambda url: b"fake"

ANSWERS = {
    "https://x/tagged": "Two Neve 1073 preamps and a rack",
    "https://x/none": "none",
    "https://x/no": "No.",
    "https://x/empty": "",
}


def fake_generate(key, prompt, json_mode=False, images=None):
    url = next(u for u in ANSWERS if u in fake_generate.cur)
    return json.dumps({"matches": "yes", "stock_photo": False, "note": "ok", "other_gear": ANSWERS[url]})


assistant._generate = fake_generate
rows = []
for u in ANSWERS:
    rows.append({"url": u, "title": "t", "image_url": "https://img/" + u[-3:]})
n = 0
for r in rows:
    fake_generate.cur = r["url"]
    n += D.run_photo_checks([r], {"ai": {"gemini_api_key": "fake"}})
assert n == 4, n
res = D.photo_results(list(ANSWERS))
assert res["https://x/tagged"]["extra"] == "Two Neve 1073 preamps and a rack", res
for u in ("https://x/none", "https://x/no", "https://x/empty"):
    assert res[u]["extra"] == "", (u, res[u])

# old table without the column gets upgraded safely
old = os.path.join(tempfile.mkdtemp(), "o.db")
c = sqlite3.connect(old)
c.execute("CREATE TABLE photo_checks (url TEXT PRIMARY KEY, matches TEXT, stock INTEGER, note TEXT, at TEXT)")
c.execute("INSERT INTO photo_checks VALUES ('u', 'yes', 0, 'n', 'now')")
D._ensure(c)
assert c.execute("SELECT extra FROM photo_checks").fetchone()[0] is None

# the card tag
from dashboard import app
html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates", "_listing_card.html")).read()
snippet = [ln for ln in html.splitlines() if "l.photo" in ln][0]
with app.test_request_context():
    def show(p):
        return render_template_string(snippet, l={"photo": p})
    assert "More gear in photos" in show(res["https://x/tagged"])
    assert "More gear in photos" not in show(res["https://x/none"])
    assert "More gear in photos" not in show({"matches": "yes", "stock": False, "note": "x"})  # old snapshot
print("OK: tagged, none/no/empty untagged, old rows fine")
