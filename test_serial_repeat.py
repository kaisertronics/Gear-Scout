"""Repeat-serial check: temp SQLite DB standing in for the store."""
import sqlite3
import tempfile
import os

import scrapers.store as store
from scrapers import serial_repeat

fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails += 1


path = os.path.join(tempfile.mkdtemp(), "t.db")
db = sqlite3.connect(path)
db.execute("CREATE TABLE seen (url TEXT, title TEXT, description TEXT, seller TEXT, source_name TEXT)")
db.execute("CREATE TABLE serial_reads (url TEXT PRIMARY KEY, serial TEXT, at TEXT)")
ads = [
    ("http://a", "Neumann U87 microphone", "serial 1295 great shape", "bob"),
    ("http://b", "Neumann U87 Ai", "S/N 1295 mint", "alice"),
    ("http://c", "Shure SM7B", "serial 5555", "carl"),
    ("http://d", "Shure SM7B", "serial 5555 again", "carl"),
    ("http://e", "Neve 1073 preamp", "serial 123", "x"),
    ("http://f", "Neve 1073 preamp", "serial 123", "y"),
    ("http://g", "Neumann U87", "serial 7777", "p"),
    ("http://h", "Focusrite Scarlett", "serial 7777", "q"),
    ("http://i", "Neumann U87 vintage", "serial 8888", "Top Track"),
    ("http://j", "Neumann U87 vintage", "serial 8888", "toptrack"),
    ("http://k", "Neumann U87 vintage", "serial 8888", ""),
]
for u, t, d, s in ads:
    db.execute("INSERT INTO seen VALUES (?,?,?,?,?)", (u, t, d, s, "x"))
db.commit()


class Ctx:
    def __enter__(self):
        self.c = sqlite3.connect(path)
        return self.c

    def __exit__(self, *a):
        self.c.close()


store._conn = lambda: Ctx()


def row(u):
    t, d, s = [(a[1], a[2], a[3]) for a in ads if a[0] == u][0]
    return {"url": u, "title": t, "description": d, "seller": s}


serial_repeat._cache.clear()
n = serial_repeat.notes([row("http://a"), row("http://c"), row("http://e"), row("http://g")])
check("two sellers flagged", "1295" in (n.get("http://a") or ""))
check("same seller not flagged", "http://c" not in n)
check("short serial not flagged", "http://e" not in n)
check("different models not flagged", "http://g" not in n)
serial_repeat._cache.clear()
n2 = serial_repeat.notes([row("http://i"), row("http://k")])
check("same dealer, spelled differently or with no seller name, not flagged", n2 == {})
check("never raises", serial_repeat.notes([{"url": None}, {}]) == {})
store._conn = lambda: 1 / 0
serial_repeat._cache.clear()
check("DB error returns {}", serial_repeat.notes([row("http://a")]) == {})

print("FAILED" if fails else "ALL OK")
raise SystemExit(1 if fails else 0)
