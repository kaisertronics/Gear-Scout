"""Photo check condition note test. Run in the dashboard container."""
import json
import sqlite3
import sys
sys.path.insert(0, "/tmp/gs")
from scrapers import assistant, store
from scrapers import deal_checks as D

assert D.cond_note("none") == "" and D.cond_note(None) == "" and D.cond_note("N/A.") == ""
assert D.cond_note("Missing knob") == "Missing knob"

answers = {
    "https://x/1": {"matches": "yes", "stock_photo": False, "note": "ok", "other_gear": "none", "condition": "Missing knob"},
    "https://x/2": {"matches": "yes", "stock_photo": False, "note": "ok", "other_gear": "none", "condition": "none"},
    "https://x/3": {"matches": "yes", "stock_photo": False, "note": "ok", "other_gear": "none"},
}
current = {}
assistant._photo = lambda url: b"fake"
assistant._generate = lambda key, prompt, json_mode=False, images=None: json.dumps(answers[current["url"]])

mem = sqlite3.connect(":memory:")


class Conn:
    def __enter__(self):
        return mem

    def __exit__(self, *a):
        return False


store._conn = lambda: Conn()
# an old-style table without the cond column must be upgraded
mem.execute("CREATE TABLE photo_checks (url TEXT PRIMARY KEY, matches TEXT, stock INTEGER, note TEXT, at TEXT)")

rows = [{"url": u, "title": "Neve 1073", "image_url": "http://img/" + u[-1]} for u in answers]
# feed each row one at a time so the fake model knows which answer to give
for r in rows:
    current["url"] = r["url"]
    assert D.run_photo_checks([r], {"ai": {"gemini_api_key": "k"}}) == 1

res = D.photo_results(list(answers))
assert res["https://x/1"]["cond"] == "Missing knob", res
assert res["https://x/2"]["cond"] == "", res
assert res["https://x/3"]["cond"] == "", res
assert "condition" in D.PHOTO_PROMPT
print("OK")
