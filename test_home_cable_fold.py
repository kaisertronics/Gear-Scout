"""Front page: cables and connectors in "New since you last looked" fold into one
"+N cables and connectors" card; a real mic stays a normal card. Run in the dashboard container."""
import re
import sys

sys.path.insert(0, ".")
import dashboard
from scrapers.home_new_filter import cap_cables
from scrapers.wanted import is_cable_term, is_gear_with_cable

CABLES = [
    "Neutrik NC3FXX XLR Connector Female 3-Pole Bumper Black Microphone Liechtenstein",
    'Tisino 25ft Shielded Audio Cable 1/4" TRS Male to XLR Female Black',
    "Monoprice 1 Meter (3ft) 8-Channel 1/4inch TRS Male to XLR Male Snake Cable",
]
MICS = ["Neumann U87 Ai Microphone", "Shure SM7B Dynamic Microphone with XLR Cable"]


def fold(t):
    return bool(is_cable_term(t)) and not is_gear_with_cable(t)


def test_fold_rule():
    kept, extra = cap_cables([{"title": t, "mic": {"hit": True}} for t in CABLES + MICS], lambda l: fold(l["title"]), cap=0)
    assert [l["title"] for l in extra] == CABLES
    assert [l["title"] for l in kept] == MICS


def test_page_renders():
    dashboard._started_at = 0  # skip the saved-copy shortcut so the page is really rendered
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    dashboard.PAGE_WAIT = 120  # wait for the real render, not the saved copy
    r = c.get("/", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    for name in ("Tisino 25ft", "Neutrik NC3FXX XLR", "Monoprice 1 Meter"):
        for m in re.finditer(r'listing-title">' + name, html):
            depth = html[:m.start()].count("<details") - html[:m.start()].count("</details>")
            assert depth >= 1, name + " is still a normal card"


if __name__ == "__main__":
    test_fold_rule()
    test_page_renders()
    print("ok")
