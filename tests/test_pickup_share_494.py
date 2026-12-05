"""Item 494: share-my-pickup draft for live starred ads (text only, nothing sent)."""
from scrapers.pickup_share import message_for, messages_for


def test_has_fields():
    m = message_for({"title": "Neve 1073", "url": "http://x/1", "seller": "Bob", "location": "Austin"})
    assert "Neve 1073" in m
    assert "http://x/1" in m
    assert "Bob" in m
    assert "Austin" in m
    assert "Time: ___" in m


def test_no_prices():
    assert "$" not in message_for({"title": "Neve 1073", "price": 900})


def test_missing_fields():
    for l in (None, {}, {"title": None, "url": "", "seller": "  ", "location": None}):
        m = message_for(l)
        assert "None" not in m
        assert "Seller: unknown" in m
        assert "Place: ___" in m
        assert "this item" in m


def test_long_title_trimmed():
    m = message_for({"title": "x" * 500})
    assert "x" * 80 in m
    assert "x" * 81 not in m
    assert len(m) < 300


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
