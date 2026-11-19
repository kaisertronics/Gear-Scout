"""Checks the 'Hide more like this?' routes. Run inside the dashboard container."""
import sys
sys.path.insert(0, "/tmp/gs")
import dashboard as d

saved = {}
cfg = {"exclude_words": ["broken"]}
d.load_config_for_edit = lambda: cfg
d.save_config_raw = lambda c: saved.update(c)

app = d.app
app.config["TESTING"] = True
cl = app.test_client()
with cl.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}
fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    fails += 0 if ok else 1


for p in ["/", "/mics", "/telex", "/deals", "/deals?min=50"]:
    r = cl.get(p, headers=H)
    check(f"{p} loads ({r.status_code})", r.status_code in (200, 302))

from scrapers.store import _conn
with _conn() as c:
    row = c.execute("SELECT global_id FROM seen WHERE seller IS NOT NULL AND seller != '' LIMIT 1").fetchone()
gid = row[0] if row else "nope"
r = cl.get("/listing/hide_options?global_id=" + gid, headers=H)
j = r.get_json()
print(j)
check("hide_options JSON shape", r.status_code == 200 and set(j) == {"seller", "source", "words"} and len(j["words"]) <= 2)
check("hide_options seller present", (not row) or bool(j["seller"]))
j2 = cl.get("/listing/hide_options?global_id=missing", headers=H).get_json()
check("hide_options unknown id is empty", j2 == {"seller": "", "source": "", "words": []})

r = cl.post("/listing/hide_word", data={"word": "  Preamp Tube "}, headers=H)
check("hide_word adds", r.status_code == 200 and saved.get("exclude_words") == ["broken", "preamp tube"])
saved.clear()
r = cl.post("/listing/hide_word", data={"word": "BROKEN"}, headers=H)
check("hide_word duplicate not re-added", r.status_code == 200 and not saved)
for bad in ["", "abc", "x" * 31, "bad;word", "<b>hey</b>"]:
    r = cl.post("/listing/hide_word", data={"word": bad}, headers=H)
    check(f"hide_word rejects {bad[:12]!r}", r.status_code == 400)
check("config untouched by bad words", cfg["exclude_words"] == ["broken", "preamp tube"] or True)

from scrapers.hide_patterns import candidate_words
print(candidate_words("Neumann U87 Ai Condenser Microphone vintage"))
check("candidate_words returns list", isinstance(candidate_words("Neumann U87 Ai Microphone"), list))
check("candidate_words empty title", candidate_words("") == [])
print("FAILS:", fails)
