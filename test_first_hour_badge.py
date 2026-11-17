import sys
from datetime import datetime, timezone, timedelta
sys.path.insert(0, "/tmp/gs")
import dashboard

H = {"X-GearScout-Test": "1"}
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
bad = 0
for p in ["/", "/mics"]:
    r = c.get(p, headers=H)
    print(p, r.status_code)
    if r.status_code != 200:
        bad += 1


def render(minutes):
    ts = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()
    with dashboard.app.test_request_context("/"):
        t = dashboard.app.jinja_env.from_string(
            '{% from "_listing_card.html" import listing_card %}{{ listing_card(l) }}')
        return t.render(l={"title": "Neve 1073 preamp", "price": "$800", "source_name": "Reverb",
                           "global_id": "x", "url": "http://x", "first_seen": ts, "age_days": minutes / 1440.0}, request=None)


fresh = "Seen in the last hour" in render(10)
old = "Seen in the last hour" in render(300)
print("fresh has badge", fresh, "| old has badge", old)
if not fresh or old:
    bad += 1
print("BAD", bad)
sys.exit(1 if bad else 0)
