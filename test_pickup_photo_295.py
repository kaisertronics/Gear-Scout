"""Pickup photo check (item 295): parsing, no-key, bad type, page renders. Gemini is faked."""
import io
import json
import sys

from scrapers import pickup_photo as P

fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails += 1


JPEG = b"\xff\xd8\xff\xe0" + b"0" * 100
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50

ANSWER = json.dumps({"make": "Universal Audio", "model": "1176LN", "serial": "A12-345",
                     "confidence": "high", "notes": "Knob missing"})
calls = []
P._ask_gemini = lambda key, mime, data: (calls.append(mime), ANSWER)[1]

from scrapers import gemini_pause
gemini_pause.paused = lambda: False  # the real pause file may be set on this machine

p = P.parse(ANSWER)
check("parse make/model", p["make"] == "Universal Audio" and p["model"] == "1176LN")
check("parse serial", p["serial"] == "A12-345" and p["confidence"] == "high")
check("parse garbage safe", P.parse("not json")["model"] == "" and P.parse("not json")["confidence"] == "low")
check("sniff types", P.sniff_type(JPEG) == "image/jpeg" and P.sniff_type(PNG) == "image/png"
      and P.sniff_type(b"GIF89a....") is None)

r = P.analyze("", JPEG)
check("no key message", "Gemini key" in (r.get("error") or ""))
gemini_pause.paused = lambda: True
check("paused message", "resting" in (P.analyze("k", JPEG).get("error") or "") and not calls)
gemini_pause.paused = lambda: False
r = P.analyze("k", b"GIF89a" + b"0" * 50)
check("bad type rejected, Gemini not called", "isn't a photo" in (r.get("error") or "") and not calls)
r = P.analyze("k", b"\xff\xd8\xff" + b"0" * (P.MAX_BYTES + 1))
check("too big rejected", "too big" in (r.get("error") or ""))
r = P.analyze("k", JPEG, "just a title")
check("good photo", r.get("ident", {}).get("model") == "1176LN" and calls == ["image/jpeg"])
check("ad text claim", r["ad"].get("title") == "just a title")

try:
    import dashboard
    app = dashboard.app
    dashboard.load_config_raw = lambda: {"ai": {"gemini_api_key": "fake"}}
    c = app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    h = {"X-GearScout-Test": "1"}
    for path in ("/pickup", "/ask", "/"):
        check("GET %s 200" % path, c.get(path, headers=h).status_code == 200)
    resp = c.post("/pickup", headers=h, data={"photo": (io.BytesIO(JPEG), "x.jpg"), "ad": ""},
                  content_type="multipart/form-data")
    check("POST shows result", resp.status_code == 200 and b"1176LN" in resp.data)
    resp = c.post("/pickup", headers=h, data={"photo": (io.BytesIO(b"hello"), "x.txt")},
                  content_type="multipart/form-data")
    check("POST bad file friendly", resp.status_code == 200 and b"JPEG, PNG or WebP" in resp.data)
    dashboard.load_config_raw = lambda: {}
    check("no-key page 200", c.get("/pickup", headers=h).status_code == 200)
except Exception as e:
    print("FAIL page test:", type(e).__name__, e)
    fails += 1

print("FAILS:", fails)
sys.exit(1 if fails else 0)
