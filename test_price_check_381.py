"""Item 381: console-module price check. No network. Run: python3 test_price_check_381.py"""
from datetime import datetime, timezone

from scrapers import desk_shelf as D

NOW = datetime(2026, 11, 30, tzinfo=timezone.utc)
SOLD = [
    ("Neve 1073 module channel strip", 600, "2026-10-01T00:00:00+00:00"),
    ("Neve 1081 EQ module", 400,"2026-09-01T00:00:00+00:00"),
    ("Neve 31102 EQ module", 300, "2026-08-01T00:00:00+00:00"),
    ("Neve 1084 EQ module", 100, "2026-07-01T00:00:00+00:00"),         # under MIN_PRICE: skipped
    ("Pair of Neve 1073 modules", 4000, "2026-10-02T00:00:00+00:00"),   # pair: skipped
    ("Neve 1073 module old", 800, "2024-01-01T00:00:00+00:00"),        # too old: skipped
    ("SSL 4000 E channel strip", 600, "2026-10-01T00:00:00+00:00"),    # only one SSL
]


def main():
    st = D.price_check_stats(SOLD, now=NOW)
    assert st == {"Neve": {"low": 300.0, "median": 400.0, "high": 600.0, "count": 3}}, st
    mod = {"title": "Neve 1073 module", "desk_kind": "Vintage module"}
    assert D.price_check_text(mod, st) == "Singles sold $300–$600, typically ~$400 (3 sales)"
    desk = {"title": "Neve 8068 console 24 channel", "desk_kind": "Whole console"}
    assert D.price_check_text(desk, st) is None
    ssl = {"title": "SSL 4000 module", "desk_kind": "Vintage module"}
    assert D.price_check_text(ssl, st) is None
    assert D.price_check_stats([], now=NOW) == {}
    assert D.price_check_stats(None, now=NOW) == {}
    assert D.price_check_text(mod, {}) is None
    cards = D.add_price_check([desk, mod, ssl], st)
    assert [c["desk_price_check"] for c in cards] == [None, D.price_check_text(mod, st), None]
    assert "desk_price_check" not in mod
    print("OK")


if __name__ == "__main__":
    main()
