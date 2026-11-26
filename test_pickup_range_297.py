"""Pickup page low/typical/high line (item 297). Renders the template with fake market dicts."""
import sys

import dashboard

fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails += 1


IDENT = {"make": "Universal Audio", "model": "1176LN", "serial": "", "confidence": "high", "notes": ""}


def render(market):
    with dashboard.app.test_request_context("/pickup"):
        return dashboard.render_template("pickup.html", has_key=True, error=None, ad_text="",
                                         result={"ident": IDENT, "market": market, "ad": {}})


html = render({"name": "UA 1176LN", "used": 1500, "n": 12, "range": "$1,200–$1,800", "range_n": 9})
check("range line", "Low–high: $1,200–$1,800, typical about $1,500 (based on 9 ads)" in html)
check("no 'not enough' when range ok", "Not enough data for a range yet" not in html)

html = render({"name": "x", "used": 1500, "n": 12})
check("range missing message", "Not enough data for a range yet" in html and "Low–high" not in html)

html = render({"name": "x", "used": 1500, "n": 12, "range": "$1,200–$1,800", "range_n": 2})
check("range_n < 3 message", "Not enough data for a range yet" in html and "Low–high" not in html)

html = render({"name": "x", "used": None, "n": 0})
check("no used value", "doesn't have enough listings" in html and "Not enough data for a range yet" not in html
      and "Low–high" not in html)

try:
    dashboard.load_config_raw = lambda: {}
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    check("GET /pickup 200", c.get("/pickup", headers={"X-GearScout-Test": "1"}).status_code == 200)
except Exception as e:
    print("FAIL page test:", type(e).__name__, e)
    fails += 1

print("FAILS:", fails)
sys.exit(1 if fails else 0)
