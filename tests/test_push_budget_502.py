import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers import push_budget as pb

U = timezone.utc
NOW = datetime(2026, 12, 5, 15, 0, tzinfo=U)


def ts(day, hour):
    return "2026-12-%02dT%02d:00:00+00:00" % (day, hour)


def test_basic():
    rows = [(ts(5, h), "New thing %d" % h) for h in range(1, 9)]  # 8 on Dec 5
    rows += [(ts(4, 3), "Deal 20% under comps"), (ts(4, 1), "plain"), (ts(4, 9), "score 90 mic")]
    rows += [(ts(5, 12), "Deal 40% under comps")]
    rows += [("2026-11-20T00:00:00+00:00", "too old"), ("garbage", "bad")]
    out = pb.report(rows, days=7, keep=5, now=NOW, tz=U)
    assert len(out) == 7 and out[0]["day"] == "2026-12-05"
    d5 = out[0]
    assert d5["total"] == 9 and d5["over_cap"] == 4 and len(d5["kept"]) == 5
    assert d5["kept"][0] == "Deal 40% under comps"
    assert d5["kept"][1] == "New thing 1 (no score)"
    d4 = out[1]
    assert d4["total"] == 3 and d4["over_cap"] == 0
    assert d4["kept"] == ["score 90 mic", "Deal 20% under comps", "plain (no score)"]
    assert all(d["total"] == 0 for d in out[2:])


def test_empty():
    out = pb.report([], now=NOW, tz=U)
    assert len(out) == 7 and sum(d["total"] for d in out) == 0


if __name__ == "__main__":
    test_basic()
    test_empty()
    print("ok")
