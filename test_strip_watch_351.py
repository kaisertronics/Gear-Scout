import os
import tempfile

from scrapers import strip_watch as sw


def ctx(n, stacks=0):
    return {"new": [{"title": "Ad %d" % i} for i in range(n)],
            "x_stacks": [{"rows": [{"title": "S%d" % i} for i in range(stacks)]}],
            "other": 5}


def main():
    d = tempfile.mkdtemp()
    p = os.path.join(d, "sw.json")
    # no drop
    sw.snapshot(ctx(40), p, today="2026-11-27")
    sw.snapshot(ctx(35), p, today="2026-11-28")
    assert sw.drops(p) == [], sw.drops(p)
    # 70% drop flagged; max-of-day kept
    p2 = os.path.join(d, "sw2.json")
    sw.snapshot(ctx(40, 10), p2, today="2026-11-27")
    sw.snapshot(ctx(8, 10), p2, today="2026-11-28")
    r = sw.drops(p2)
    assert len(r) == 1 and r[0]["strip"] == "new" and r[0]["prev"] == 40 and r[0]["now"] == 8 and r[0]["lost_pct"] == 80, r
    # small prev ignored
    p3 = os.path.join(d, "sw3.json")
    sw.snapshot(ctx(4), p3, today="2026-11-27")
    sw.snapshot(ctx(0), p3, today="2026-11-28")
    assert sw.drops(p3) == []
    # 7-day cap
    p4 = os.path.join(d, "sw4.json")
    for i in range(1, 10):
        sw.snapshot(ctx(5), p4, today="2026-11-%02d" % i)
    assert len(sw._load(p4)) == 7
    # bad path never raises
    bad = os.path.join(d, "nope", "x.json")
    sw.snapshot(ctx(5), bad, today="2026-11-28")
    assert sw.drops(bad) == []
    print("ok")


main()
