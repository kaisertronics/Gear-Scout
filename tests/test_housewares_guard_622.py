"""Housewares word guard (622): Telex terms behind lamp / furniture / decor ads are grouped for /health."""
from datetime import datetime, timezone
from scrapers import housewares_guard as hg

NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
FRESH = "2026-12-12T10:00:00+00:00"
OLD = "2026-12-01T10:00:00+00:00"


def _match(r):
    t = (r.get("title") or "").lower()
    return [w for w in ("swag", "ludwig", "neumann") if w in t]


def test_groups_by_term():
    rows = [
        {"title": "Mid Century Swag Pendant Light", "price": 40, "first_seen": FRESH},
        {"title": "Vintage Swag Pendant Lamp brass", "price": 55, "first_seen": FRESH},
        {"title": "Ludwig coffee table decor piece", "price": 80, "first_seen": FRESH},
        {"title": "Neumann U87 Microphone", "price": 2000, "first_seen": FRESH},
        {"title": "Swag pendant light old", "price": 5, "first_seen": OLD},
        {"title": "Swag pendant light starred", "price": 9, "first_seen": FRESH, "favorite": True},
        {"title": "Mid Century Swag Pendant Light", "price": 40, "first_seen": FRESH},
    ]
    out = hg.build(rows, _match, now=NOW)
    assert [g["term"] for g in out] == ["swag", "ludwig"]
    assert out[0]["count"] == 2 and len(out[0]["examples"]) == 1
    assert out[1]["kinds"] == ["furniture/decor"]


def test_kind():
    assert hg.kind({"title": "Danish chandelier"}) == "lighting"
    assert hg.kind({"title": "Leather sofa"}) == "furniture/decor"
    assert hg.kind({"title": "Neumann U87 Microphone"}) == ""
    assert hg.kind({"title": "Studio monitor stand table"}) == ""
    assert hg.kind({"title": None}) == ""


def test_bad_rows_ignored():
    assert hg.build([None, {}, {"title": 5}], _match, now=NOW) == []
    assert hg.build(None, _match, now=NOW) == []


if __name__ == "__main__":
    test_groups_by_term()
    test_kind()
    test_bad_rows_ignored()
    print("ok")
