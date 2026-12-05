"""Item 485: stale-comp note on Favorites (stored data only, nothing sent)."""
from datetime import datetime, timedelta, timezone

from scrapers.stale_comp import NOTE, is_stale, notes_for

NOW = datetime(2026, 12, 4, tzinfo=timezone.utc)


def _iso(days):
    return (NOW - timedelta(days=days)).isoformat()


def test_is_stale_boundaries():
    assert is_stale(_iso(91), NOW)
    assert not is_stale(_iso(90), NOW)
    assert not is_stale(_iso(5), NOW)


def test_missing_or_bad_date_shows_nothing():
    for v in (None, "", "garbage", 12):
        assert not is_stale(v, NOW)


def test_z_and_naive_dates():
    assert is_stale("2026-01-01T00:00:00Z", NOW)
    assert is_stale("2026-01-01T00:00:00", NOW)


def test_notes_for():
    ls = [{"global_id": "a", "title": "old"}, {"global_id": "b", "title": "new"},
          {"global_id": "c", "title": "none"}, {"title": "noid"}]
    look = {"old": _iso(200), "new": _iso(3)}
    out = notes_for(ls, lambda t: look.get(t), NOW)
    assert out == {"a": NOTE}


def test_lookup_error_is_safe():
    def boom(t):
        raise RuntimeError("x")
    assert notes_for([{"global_id": "a", "title": "t"}], boom, NOW) == {}
    assert notes_for(None, boom, NOW) == {}


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
