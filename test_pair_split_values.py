"""Pair-split used values: pair ads get their own TOTAL-price index; singles unchanged.
Run in the container: docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/test_pair_split_values.py"""
import sqlite3
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import market_value as M
from scrapers import pair_guard as G
import scrapers.store as store

SINGLE = "Avantone Pro CLA-10A Active Studio Monitor Black"
PAIR = "Avantone Pro CLA-10A Active Studio Monitor Pair Black"


def build(rows):
    """Run the real _build_index over an in-memory DB of (title, price) rows."""
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE seen (title TEXT, price TEXT, description TEXT, first_seen TEXT, duplicate INT,"
               " country TEXT, url TEXT)")
    now = datetime.now(timezone.utc).isoformat()
    for i, (t, p) in enumerate(rows):
        db.execute("INSERT INTO seen VALUES (?,?,?,?,0,'US',?)", (t, p, "", now, f"u{i}"))
    db.commit()
    orig = store._conn
    store._conn = lambda: db
    try:
        M._cache.update(at=0.0, idx=None)
        return M._build_index()
    finally:
        store._conn = orig


singles = [(SINGLE, f"${p}") for p in (400, 420, 430, 450, 470)]
pairs2 = [(PAIR, "$800"), (PAIR + " ", "$850")]
idx_a = build(singles)
k = M._key(SINGLE)
assert k and k == M._key(PAIR), (k, M._key(PAIR))

# fewer than 3 pair comps -> None
build(singles + pairs2)
M._cache.update(at=time.time())
assert M.pair_value(PAIR) == (None, 0), M.pair_value(PAIR)

# 3+ pair comps -> median of totals
idx_b = build(singles + pairs2 + [(PAIR + "  ", "$900")])
M._cache.update(at=time.time())
v, n = M.pair_value(PAIR)
assert n == 3 and v == 850, (v, n)
assert M.pair_value("Some Unknown Thing 123") == (None, 0)

# singles index unaffected by pair ads
assert idx_a == idx_b, (idx_a, idx_b)

# junk pair ads (lot, kit, &, partial) do not count
idx_c = build(singles + [(PAIR + " lot", "$100"), (PAIR + " kit", "$100"), (PAIR + " & stand", "$100")])
assert not (M._cache["pairs"] or {}).get(k), M._cache["pairs"]

# pair_guard uses the pair value
M._cache.update(pairs={k: (850, 6)}, idx={k: (430, 9)}, at=time.time())
USED_SINGLE = 430
assert G.total_under_pct(PAIR, "$850", 0, USED_SINGLE) == 0
assert G.near_market(PAIR, "$800", 50, USED_SINGLE)
assert not G.near_market(PAIR, "$425", 0, USED_SINGLE)       # 50% under the pair median
assert G.total_under_pct(PAIR, "$425", 0, USED_SINGLE) == 50

# no pair value -> old behaviour (compares to the passed used value)
M._cache.update(pairs={})
assert G.total_under_pct(PAIR, "$800", 50, 850) == 0

print("test_pair_split_values: OK")
