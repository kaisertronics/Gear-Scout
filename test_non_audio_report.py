"""Tests the non-audio Telex report (read-only, no database needed)."""
from datetime import datetime, timedelta, timezone

from scrapers import non_audio_report as nar


def main():
    now = datetime.now(timezone.utc)
    fresh = (now - timedelta(hours=2)).isoformat()
    old = (now - timedelta(hours=40)).isoformat()
    rows = [
        {"title": "Bauer 15 Amp Electric Breaker Hammer 35 lb", "price": "$100", "first_seen": fresh},
        {"title": "Bauer Jack Hammer demolition", "price": "$90", "first_seen": fresh},
        {"title": "Bauer 15 Amp Electric Breaker Hammer 35 lb", "price": "$100", "first_seen": fresh},  # same ad twice
        {"title": "Bauer Jackhammer old", "price": "$80", "first_seen": old},                          # too old
        {"title": "Bauer Breaker Hammer starred", "price": "$70", "first_seen": fresh, "favorite": 1},  # starred
        {"title": "Neumann U87 Ai Microphone", "price": "$2000", "first_seen": fresh},                # real gear
        {"title": "Air Compressor 6 gallon", "price": "$50", "first_seen": fresh},                    # no term match
    ]

    def match(r):
        t = r["title"].lower()
        return [w for w in ("bauer", "neumann") if w in t]

    out = nar.build(rows, match, now=now)
    assert [g["term"] for g in out] == ["bauer"], out
    g = out[0]
    assert g["count"] == 2, g
    assert len(g["examples"]) == 2 and "power tool" in g["reasons"], g
    # limit and examples respected
    assert nar.build(rows, match, limit=0, now=now) == []
    assert len(nar.build(rows, match, examples=1, now=now)[0]["examples"]) == 1
    # bad rows never raise
    assert nar.build([None, {"title": None}, {}], match, now=now) == []
    assert nar.build(None, match) == []
    # a broken matcher is skipped, not fatal
    def boom(r):
        raise ValueError("x")
    assert nar.build(rows, boom, now=now) == []
    print("non-audio report: OK")


if __name__ == "__main__":
    main()
