import sys
import os
sys.path.insert(0, "/app")
import scrapers
if os.path.isdir("/tmp/gs/scrapers"):  # test copies override the installed ones
    scrapers.__path__.insert(0, "/tmp/gs/scrapers")
from scrapers import fb_chatter as fc

ok = True


def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    ok = ok and bool(cond)


hidden = ["Looking for a Neve preamp", "Looking for vintage mic", "looking for Distressor",
          "Selling my band gear", "Selling my band stuff", "Selling my band",
          "ISO 1176 compressor", "ISO tube mic", "ISO anything"]
kept = ["Neve 1073 preamp", "Looking glass monitor"]
visible = ["U87 mic"]
terms = fc.learn(hidden, kept, visible)
print(sorted(terms))
check("learns 'looking for'", "looking for" in terms)
check("learns 'iso'", "iso" in terms)
check("learns 'selling my band'-ish 'my band'", "my band" in terms)
check("no gear words", not ({"neve", "preamp", "mic", "compressor"} & terms))
check("favorite veto", "looking" not in terms and "glass" not in terms)
check("two hides not enough", "anything" not in terms)

fb = {"source_name": "Facebook Marketplace", "title": "Looking for a Neve 1073"}
cl = {"source_name": "Craigslist", "title": "Looking for a Neve 1073"}
fav = dict(fb, favorite=1)
good = {"source_name": "Facebook Marketplace", "title": "Neve 1073 preamp"}
out = fc.drop_chatter([fb, cl, fav, good], terms=terms)
check("drops FB chatter only", out == [cl, fav, good])
check("empty terms keeps all", fc.drop_chatter([fb], terms=frozenset()) == [fb])

# live read-only learn + page renders
t = fc.learned_terms(force=True)
print("live learned:", len(t), sorted(t)[:30])
import dashboard
app = dashboard.app
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for path in ("/", "/mics"):
    r = c.get(path, headers={"X-GearScout-Test": "1"})
    check("GET %s 200 (%s)" % (path, r.status_code), r.status_code == 200)
print("ALL OK" if ok else "SOME FAILED")
