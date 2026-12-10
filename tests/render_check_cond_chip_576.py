import re
import dashboard
from jinja2 import Template

app = dashboard.app
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for p in ("/", "/mics"):
    r = c.get(p, headers={"X-GearScout-Test": "1"})
    print(p, r.status_code)

src = open("/tmp/gs/templates/_listing_card.html", encoding="utf-8").read()
with app.test_request_context("/"):
    for chip in ("mint", "repair"):
        html = app.jinja_env.from_string(
            "{% set l = l %}" + re.search(r"\{% if l\.cond_chip == 'mint' %\}.*?\{% endif %\}", src).group(0)
        ).render(l={"cond_chip": chip})
        print(chip, "mint wording" in html, "needs-repair wording" in html)
