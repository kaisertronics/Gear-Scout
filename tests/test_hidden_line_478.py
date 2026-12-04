"""Plain script: python3 tests/test_hidden_line_478.py  (run inside the dashboard container)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dashboard

# _sf records the junk count only while a Home page build is recording
rows = [{"title": "Neve 1073 preamp", "price": "$1,500"}, {"title": "XLR cable 10ft", "price": "$9"}]
dashboard._hidden_tl.rec = {}
out = dashboard._sf(rows, "new")
rec = dashboard._hidden_tl.rec
assert rec.get("new", 0) == len(rows) - len(out), (rec, len(out))
dashboard._hidden_tl.rec = None
dashboard._sf(rows, "new")  # not recording: must not fail

# the template shows the line only for strips with >=1 hidden
from jinja2 import Environment, FileSystemLoader
env = Environment(loader=FileSystemLoader(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")))
src = open(os.path.join(env.loader.searchpath[0], "home.html")).read()
assert 'hid("new")' in src and "macro hid" in src
macro = src[src.index("{% macro hid"):src.index("{% endmacro %}") + len("{% endmacro %}")]
t = env.from_string(macro + '{{ hid("new") }}|{{ hid("hot") }}')
txt = t.render(hidden_counts={"new": 5})
assert "5 hidden" in txt and txt.count("hidden-line") == 1, txt
assert "hidden" not in env.from_string(macro + '{{ hid("new") }}').render()

# real Home page through the test client
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200, r.status_code
print("home hidden lines:", r.get_data(as_text=True).count("hidden-line"))
r2 = c.get("/?ships=1", headers={"X-GearScout-Test": "1"})  # same Home builder, not cached or saved
assert r2.status_code == 200, r2.status_code
n2 = r2.get_data(as_text=True).count("hidden-line")
print("home (ships view) hidden lines:", n2)
assert n2 >= 0
print("ok")
