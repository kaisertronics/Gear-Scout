"""Item 602: empty Home strips say why (freshness), without touching freshness.py.
Home is served from a saved copy, so this checks the template compiles and holds the wording,
and that / still answers 200.
Run: docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/test_empty_strip_602.py
"""
import sys

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
import dashboard  # noqa: E402

app = dashboard.app
src = open("/tmp/gs/templates/home.html").read()
assert "Older ads are left out on purpose" in src
assert "last 3 days" in src and "last 7" in src
app.jinja_env.get_template("home.html")  # compiles
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
assert c.get("/", headers={"X-GearScout-Test": "1"}).status_code == 200
print("ok")
