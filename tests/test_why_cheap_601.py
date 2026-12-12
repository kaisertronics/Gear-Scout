"""Item 601: "Why it looks cheap" line on Hot deals / Steals cards (macro flag why=True).

Run (inside the dashboard container, files copied to /tmp/gs):
    docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/test_why_cheap_601.py
"""
import sys

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
import dashboard  # noqa: E402

app = dashboard.app
dashboard._value_basis_note = lambda l: "Based on 6 sold prices"
app.jinja_env.filters["value_basis_note"] = dashboard._value_basis_note

SRC = ("{% from '_listing_card.html' import listing_card %}"
       "{{ listing_card(l, why_cheap=True) }}|||{{ listing_card(l) }}")
from collections import defaultdict  # noqa: E402


class L(defaultdict):
    """A listing where every missing key is None, like a bare card."""
    def __getattr__(self, k):
        return self[k]


l = {"title": "Neumann U87 Ai", "url": "https://x/1", "price": "$1,200", "source": "Reverb",
     "comp": {"pct": 55, "ref": "$2,700", "est": False, "label": "Used market"}}
with app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
    from flask import session
    session["authenticated"] = True
    html = app.jinja_env.from_string(SRC).render(l=L(lambda: None, l))
with_why, without = html.split("|||")
assert "Why it looks cheap" in with_why and "Based on 6 sold prices" in with_why and "$2,700" in with_why
assert "Why it looks cheap" not in without
print("ok")
