import dashboard
from flask import render_template_string
l = {"title": "Neve 1073 Preamp", "url": "https://example.com/a", "price": "$750", "source_name": "Reverb",
     "global_id": "x1", "tags": "", "age_days": 1}
with dashboard.app.test_request_context("/deals", headers={"X-GearScout-Test": "1"}):
    from flask import session
    session["authenticated"] = True
    html = render_template_string(
        "{% from '_listing_card.html' import listing_card %}{{ listing_card(l) }}", l=l)
i = html.find("listing-bought-form")
print("has button", "Bought it" in html)
print(html[i - 20:i + 700])
