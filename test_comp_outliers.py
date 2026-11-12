import sys
import sqlite3
from contextlib import contextmanager
sys.path.insert(0, "/tmp/gs")
from scrapers import market_value as mv
import scrapers.store as store

ASKS = {
    "out": [749, 789, 900, 930, 930, 950, 8790, 9564, 7500],
    "norm": [800, 850, 900, 950, 1000],
    "four": [500, 600, 700, 9000],
}


def run():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE seen (title, price, description, first_seen, duplicate, country)")
    db.execute("CREATE TABLE confirmed_sales (title, price, at)")
    keys = {}
    for name, vs in ASKS.items():
        for i, v in enumerate(vs):
            t = f"{name} widget {i}"
            keys[t] = name
            db.execute("INSERT INTO seen VALUES (?,?,?,?,0,'US')", (t, f"${v}", "", "2999-01-01T00:00:00+00:00"))
    db.commit()

    @contextmanager
    def fake_conn():
        yield db

    orig = (store._conn, mv._key, mv._tier, mv._ensure_sales)
    store._conn = fake_conn
    mv._key = lambda t: keys.get(t)
    mv._tier = lambda t, d: "used"
    mv._ensure_sales = lambda c: None
    try:
        return mv._build_index(), dict(mv._cache["samples"]["asks"]), dict(mv._cache["tiers"])
    finally:
        store._conn, mv._key, mv._tier, mv._ensure_sales = orig
        mv._cache.update(at=0.0, idx=None)


idx, samples, tiers = run()
print(idx)
assert 900 <= idx["out"][0] <= 950, idx["out"]
assert idx["out"][1] == 6 and max(samples["out"]) == 950
assert tiers["out"]["used"][0] <= 950
assert idx["norm"] == (900, 5) and samples["norm"] == sorted(ASKS["norm"])
assert idx["four"][1] == 4 and 9000 in samples["four"]
print("comp outliers OK")
