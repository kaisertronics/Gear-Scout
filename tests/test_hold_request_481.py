"""Item 481: hold-request draft for live starred ads (text only, nothing sent)."""
from scrapers.hold_request import hold_message, messages_for


def test_mentions_title_and_48_hours():
    m = hold_message("Neve 1073 preamp")
    assert "Neve 1073 preamp" in m
    assert "48 hours" in m


def test_no_price_promises():
    m = hold_message("Neve 1073 preamp")
    assert "$" not in m
    assert "offer" not in m.lower()


def test_missing_title():
    for t in (None, "", "   "):
        m = hold_message(t)
        assert "this item" in m
        assert "None" not in m


def test_long_title_trimmed():
    assert len(hold_message("x" * 500)) < 300


def test_only_live_ads_get_a_draft():
    ads = [{"global_id": "a", "title": "One"}, {"global_id": "b", "title": "Two"}, {"title": "no id"}]
    out = messages_for(ads, {"a"})
    assert list(out) == ["a"]
    assert set(messages_for(ads)) == {"a", "b"}
    assert messages_for(None) == {}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
