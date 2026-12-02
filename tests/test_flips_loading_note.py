import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dashboard
from scrapers import bg_cache

NOTE = "Flip ideas are loading, refresh in a minute"


def _render(suggestions):
    """Open /flips with the background cache pretending to hold `suggestions` (nothing is searched)."""
    real_get = bg_cache.get

    def fake_get(key, compute, secs, default=None):
        if key == "flip_suggestions":
            return suggestions
        return []

    bg_cache.get = fake_get
    try:
        c = dashboard.app.test_client()
        with c.session_transaction() as s:
            s["authenticated"] = True
        r = c.get("/flips", headers={"X-GearScout-Test": "1"})
        return r.status_code, r.get_data(as_text=True)
    finally:
        bg_cache.get = real_get


def test_note_shown_when_cache_never_filled():
    bg_cache._state.pop("flip_suggestions", None)
    code, html = _render([])
    assert code == 200
    assert NOTE in html


def test_note_hidden_when_search_really_found_nothing():
    bg_cache._state["flip_suggestions"] = {"at": 1.0, "busy": False, "data": []}
    try:
        code, html = _render([])
    finally:
        bg_cache._state.pop("flip_suggestions", None)
    assert code == 200
    assert NOTE not in html
    assert "No listings clear the bar" in html


def test_note_hidden_when_items_exist():
    bg_cache._state.pop("flip_suggestions", None)
    item = {"url": "http://example.com/a", "title": "Neve 1073 preamp", "source_name": "Reverb", "location": "",
            "flip": {"buy": 800, "resale": 1300, "net": 1100, "ship": 40, "profit": 260, "pct": 32, "n": 6, "basis": "sold"}}
    code, html = _render([item])
    assert code == 200
    assert NOTE not in html
    assert "Neve 1073" in html


if __name__ == "__main__":
    test_note_shown_when_cache_never_filled()
    test_note_hidden_when_search_really_found_nothing()
    test_note_hidden_when_items_exist()
    print("ok")
