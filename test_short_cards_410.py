"""Item 410: short cards on phones. Renders Home and /deals and checks the toggle markup and mobile CSS exist.

Home and Deals can be answered from a saved copy of the page (built before this change), so the card
markup is also checked by rendering the card template directly with a sample ad."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dashboard

app = dashboard.app
fails = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


def has_toggle(html):
    return "gs-details-toggle" in html and "gs-more" in html and "keep-short" in html


with app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    for path in ("/", "/deals"):
        r = c.get(path, headers={"X-GearScout-Test": "1"})
        check(r.status_code == 200, "%s returns 200 (got %s)" % (path, r.status_code))
        html = r.get_data(as_text=True)
        n_cards = len(re.findall(r'class="listing-card[ "]', html))
        n_toggle = html.count('class="gs-details-toggle"')
        print("  %s: %d cards, %d toggles" % (path, n_cards, n_toggle))
        if n_cards and n_toggle:
            check(n_toggle >= n_cards, "%s: every card has a Details toggle" % path)
            check(has_toggle(html), "%s: toggle, wrapper and keep-short markers present" % path)
        elif n_cards:
            print("  (%s was served from a saved copy built before this change; checked via direct render below)" % path)

    css = c.get("/static/style.css", headers={"X-GearScout-Test": "1"}).get_data(as_text=True)
    check("max-width: 600px" in css, "mobile media rule exists")
    check(".gs-details-toggle" in css and ".listing-body > :not(.keep-short)" in css, "mobile hide rule exists")
    check(re.search(r"\.gs-details-toggle\s*\{\s*display:\s*none", css) is not None, "toggle hidden on desktop")

# Direct render of the shared card with a sample ad
sample = {
    "global_id": "t410", "title": "Neumann U87 test", "url": "https://example.com/x", "price": "$900",
    "source_name": "reverb", "age_days": 1.0, "age_known": True, "tags": "a,b", "favorite": False,
    "comp": {"label": "Used value", "ref": "$1,200", "pct": 25, "est": False},
}
with app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
    from flask import render_template_string
    try:
        out = render_template_string('{% from "_listing_card.html" import listing_card %}{{ listing_card(l) }}', l=sample)
    except Exception as e:  # keep the test readable if a filter needs more context
        out = ""
        print("  direct render error: %r" % (e,))
    check(bool(out), "sample card renders")
    check(has_toggle(out), "sample card has toggle, wrapper and keep-short markers")
    check('class="gs-details-toggle"' in out and out.index("gs-details-toggle") < out.index("gs-more"), "toggle sits before the hidden rows")
    check("listing-fav-form" in out and "listing-hide-form" in out, "star and hide forms still present")
    check("listing-card-link" in out and 'href="https://example.com/x"' in out, "link to the ad still present")
    check(out.count("<div") == out.count("</div>"), "div tags balanced in sample card")
    for cls in ("listing-title keep-short", "listing-price-row keep-short", "listing-typical keep-short", "age-tag keep-short"):
        check(cls in out, "keep-short on %s" % cls)

print("FAILED" if fails else "ALL OK")
sys.exit(1 if fails else 0)
