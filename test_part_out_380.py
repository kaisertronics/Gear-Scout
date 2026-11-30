"""Item 380: desk part-out value. No network. Run: python3 test_part_out_380.py"""
from datetime import datetime, timezone

from scrapers import desk_shelf as D

NOW = datetime(2026, 11, 30, tzinfo=timezone.utc)
SOLD = [
    ("Neve 1073 module channel strip", 1500, "2026-10-01T00:00:00+00:00"),
    ("Neve 1081 EQ module", 900, "2026-09-01T00:00:00+00:00"),
    ("Neve 31102 EQ module", 700, "2026-08-01T00:00:00+00:00"),
    ("Pair of Neve 1073 modules", 4000, "2026-10-02T00:00:00+00:00"),   # pair: skipped
    ("Neve 1073 module old", 800, "2024-01-01T00:00:00+00:00"),        # too old: skipped
    ("SSL 4000 E channel strip", 600, "2026-10-01T00:00:00+00:00"),    # only one SSL
]


def main():
    st = D.part_out_stats(SOLD, now=NOW)
    assert st == {"Neve": {"total": 3100.0, "count": 3}}, st
    desk = {"title": "Neve 8068 console 24 channel", "desk_kind": "Whole console"}
    assert D.part_out_text(desk, st) == "Parted out: ~$3,100 from 3 module sales"
    mod = {"title": "Neve 1073 module", "desk_kind": "Vintage module"}
    assert D.part_out_text(mod, st) is None
    ssl = {"title": "SSL 4000 console", "desk_kind": "Whole console"}
    assert D.part_out_text(ssl, st) is None
    assert D.part_out_stats([], now=NOW) == {}
    assert D.part_out_stats(None, now=NOW) == {}
    assert D.part_out_text(desk, {}) is None
    cards = D.add_part_out([desk, mod, ssl], st)
    assert [c["desk_part_out"] for c in cards] == [D.part_out_text(desk, st), None, None]
    assert "desk_part_out" not in desk  # originals untouched
    print("ok")


if __name__ == "__main__":
    main()
