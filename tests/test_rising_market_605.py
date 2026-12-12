import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers import rising_market  # noqa: E402

NOW = datetime(2026, 12, 11, tzinfo=timezone.utc)


def build(path):
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE seen (title TEXT, price TEXT, first_seen TEXT, favorite INTEGER DEFAULT 0, duplicate INTEGER DEFAULT 0)")

    def add(title, price, days, fav=0):
        c.execute("INSERT INTO seen VALUES (?,?,?,?,0)", (title, price, (NOW - timedelta(days=days)).isoformat(), fav))

    add("Universal Audio 1176LN compressor", "$2000", 5, 1)
    # rising model: old ~1000, new ~1300 (+30%)
    for i, p in enumerate((950, 1000, 1050)):
        add("Neve 1073 preamp unit %d" % i, "$%d" % p, 60 + i)
    for i, p in enumerate((1250, 1300, 1350)):
        add("Neve 1073 preamp unit %d" % (10 + i), "$%d" % p, 5 + i)
    add("Neve 1073 preamp starred", "$1300", 3, 1)
    # falling model must not show
    for i, p in enumerate((2000, 2100, 2200)):
        add("Distressor compressor old %d" % i, "$%d" % p, 60 + i)
    for i, p in enumerate((1000, 1100, 1200)):
        add("Distressor compressor new %d" % i, "$%d" % p, 5 + i)
    add("Distressor compressor starred", "$1100", 4, 1)
    c.commit()
    c.close()


def main():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "t.db")
    build(path)
    rows = rising_market.rising_models(path, now=NOW)
    names = [r["model"] for r in rows]
    print(rows)
    assert all("rise_pct" in r and "old_n" in r and "new_n" in r for r in rows)
    assert not any("Distressor" in n for n in names), "falling model leaked"
    assert rows and rows[0]["new"] > rows[0]["old"] and rows[0]["rise_pct"] >= 15
    assert rising_market.rising_models(path, now=NOW, min_rise=500) == []
    # empty DB with no stars returns []
    p2 = os.path.join(d, "e.db")
    c = sqlite3.connect(p2)
    c.execute("CREATE TABLE seen (title TEXT, price TEXT, first_seen TEXT, favorite INTEGER DEFAULT 0, duplicate INTEGER DEFAULT 0)")
    c.commit()
    c.close()
    assert rising_market.rising_models(p2, now=NOW) == []
    print("OK")


if __name__ == "__main__":
    main()
