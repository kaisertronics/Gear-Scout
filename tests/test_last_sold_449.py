import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from datetime import datetime, timedelta, timezone
from scrapers import last_sold as ls


def _ago(d):
    return (datetime.now(timezone.utc) - timedelta(days=d)).isoformat()


def run():
    bad = []
    rows = [
        ("u1", "Shure SM7B Dynamic Microphone", 300, _ago(40)),
        ("u2", "Shure SM7B Dynamic Microphone", 280, _ago(5)),
        ("u3", "Neumann U87 Ai Microphone", 1500, _ago(120)),
        ("u4", "Universal Audio 1176LN Compressor", 1800, _ago(10)),
    ]
    ls._load_rows = lambda: rows  # never touches the real database
    ls._cache.update(at=0.0, map=None)
    ls._map_blocking()  # a page never waits for the first build (it builds in the background)

    r = ls.last_sold("Shure SM7B mic")
    if not r or r["price"] != 280 or r["days"] != 5:
        bad.append(("newest wins", r))
    if ls.last_sold("Shure SM7B mic", "u2") is not None:
        bad.append(("same url should hide", None))
    r = ls.last_sold("Neumann U87 Ai")
    if r is not None:
        bad.append(("90-day cutoff", r))
    r = ls.last_sold("Shure SM7B windscreen foam cover")
    if r is not None:
        bad.append(("accessory", r))
    for t in ("", None, "Microphone", "random stuff for sale"):
        if ls.last_sold(t) is not None:
            bad.append(("no key", t))
    return bad


if __name__ == "__main__":
    b = run()
    print("FAIL" if b else "OK", b)
    sys.exit(1 if b else 0)
