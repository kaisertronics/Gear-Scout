import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from datetime import datetime, timedelta, timezone
from scrapers import last_sold as ls


def _ago(d):
    return (datetime.now(timezone.utc) - timedelta(days=d)).isoformat()


def _one(rows):
    m = ls.build_map(rows)
    return list(m.values())[0] if m else None


def run():
    bad = []
    t = "Golden Age Project R1 Ribbon Microphone"
    # junk $29 sale is the newest; four sales around $159 -> junk dropped, newest sane wins
    rows = [
        ("j", t, 29, _ago(7)),
        ("a", t, 155, _ago(10)),
        ("b", t, 159, _ago(20)),
        ("c", t, 165, _ago(30)),
        ("d", t, 160, _ago(40)),
    ]
    r = _one(rows)
    if not r or r["url"] != "a" or r["price"] != 155:
        bad.append(("outlier dropped, newest sane chosen", r))
    if r and set(r) != {"price", "at", "url"}:
        bad.append(("shape", r))
    # too-high outlier dropped as well
    r = _one([("hi", t, 900, _ago(1))] + rows[1:])
    if not r or r["url"] != "a":
        bad.append(("high outlier", r))
    # fewer than 3 sales: unchanged (newest wins even if cheap)
    r = _one([("j", t, 29, _ago(7)), ("a", t, 155, _ago(10))])
    if not r or r["url"] != "j" or r["price"] != 29:
        bad.append(("<3 unchanged", r))
    return bad


if __name__ == "__main__":
    b = run()
    print("FAIL" if b else "OK", b)
    sys.exit(1 if b else 0)
