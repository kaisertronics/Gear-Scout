"""Item 469: Favorites shows a muted line when a starred model's used asking price moved 15%+ in 30 days."""
import sys
import time
from datetime import datetime, timedelta, timezone
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import value_drift as vd


def _rows(now, title, recent, prior):
    rows = []
    for i, p in enumerate(recent):
        rows.append((title + (" " * i), "$%d" % p, (now - timedelta(days=2 + i)).isoformat()))
    for i, p in enumerate(prior):
        rows.append((title + (" " * i), "$%d" % p, (now - timedelta(days=35 + i)).isoformat()))
    return rows


def run():
    bad = []
    now = datetime.now(timezone.utc)
    t = "Neumann U87 Ai large diaphragm condenser microphone"
    # distinct prices so ad-dedupe keeps all
    d = vd.drift_from_rows(_rows(now, t, [2300, 2350, 2400, 2450], [1950, 2000, 2050, 2100]), now)
    if len(d) != 1:
        bad.append(("expected one moved model", d))
    else:
        v = list(d.values())[0]
        if not (0.15 < v["pct"] < 0.25):
            bad.append(("pct", v))
    # too few ads in a window
    if vd.drift_from_rows(_rows(now, t, [2300, 2350, 2400], [1950, 2000, 2050, 2100]), now):
        bad.append(("3 recent ads should not count", None))
    # small move
    if vd.drift_from_rows(_rows(now, t, [2100, 2150, 2200, 2250], [2000, 2050, 2100, 2150]), now):
        bad.append(("small move should not show", None))
    # lines: max 3, wording, only starred models
    fake = {"a": {"pct": 0.18, "now": 2404}, "b": {"pct": -0.2, "now": 500}, "c": {"pct": 0.3, "now": 900},
            "d": {"pct": 0.16, "now": 700}}
    from scrapers import market_value as mv
    real_key = mv._key
    mv._key = lambda title: {"Neumann U87": "neumann u87", "x": "b", "y": "c", "z": "d", "w": "a"}.get(title)
    try:
        favs = [{"title": k} for k in ("Neumann U87", "x", "y", "z", "w")]
        fake["neumann u87"] = {"pct": 0.18, "now": 2404}
        lines = vd.lines_for(favs, fake)
        if len(lines) != 3:
            bad.append(("max 3 lines", lines))
        if lines and "Neumann U87 used prices are up 18% in the last 30 days (about $2,400 now)" not in lines[-1] \
                and not any("up 18%" in x and "$2,400" in x for x in lines):
            bad.append(("wording", lines))
        if vd.lines_for([{"title": "nothing"}], fake):
            bad.append(("unstarred model shown", None))
    finally:
        mv._key = real_key
    # cold cache never waits and returns empty
    real_compute = vd._compute

    def slow(now=None):
        time.sleep(1.0)
        return {"k": {"pct": 0.2, "now": 100}}
    vd._compute = slow
    vd._cache.update(at=0.0, data={}, ok=False)
    vd._busy[0] = False
    try:
        t0 = time.time()
        r = vd.lines_for([{"title": "anything"}])
        if time.time() - t0 > 0.5 or r:
            bad.append(("cold call waited or returned data", r))
        end = time.time() + 5
        while time.time() < end and not vd._cache["ok"]:
            time.sleep(0.05)
        if not vd._cache["ok"]:
            bad.append(("background refresh never finished", None))
    finally:
        vd._compute = real_compute
        vd._cache.update(at=0.0, data={}, ok=False)
    return bad


if __name__ == "__main__":
    b = run()
    print("FAIL" if b else "OK", b)
    sys.exit(1 if b else 0)
