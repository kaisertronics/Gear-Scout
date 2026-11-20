import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import model_hide_dim as m
from scrapers.enrich import model_key

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE seen (title TEXT, hidden INTEGER, favorite INTEGER)")
rows = [
    ("Peluso 2247 tube microphone", 1, 0),
    ("Peluso 2247 SE mic", 1, 0),
    ("Peluso 2247 Tube Condenser", 1, 0),
    ("Peluso P12 ribbon microphone", 0, 1),
    ("Peluso P12 ribbon mic", 1, 0),
    ("Peluso P12 ribbon mic mint", 1, 0),
    ("Peluso P12 ribbon microphone case", 1, 0),
]
conn.executemany("INSERT INTO seen VALUES (?,?,?)", rows)
data = conn.execute("SELECT title, hidden, favorite FROM seen WHERE hidden=1 OR favorite=1").fetchall()
keys = m.compute(data)
print("model keys:", model_key("Peluso 2247 tube microphone"), model_key("Peluso P12 ribbon microphone"))
print("dim set:", sorted(keys))

assert m.is_dim({"title": "Peluso 2247 tube mic for sale"}, keys), "hidden Peluso model should dim"
assert not m.is_dim({"title": "Peluso P12 ribbon microphone"}, keys), "starred P12 must stay bright"
assert not m.is_dim({"title": "Peluso 2247 tube mic", "favorite": 1}, keys), "starred ad stays bright"
assert not m.is_dim({"title": "Neumann U87 Ai"}, keys), "other model stays bright"
assert not m.is_dim({"title": "Peluso 2247 tube mic"}, frozenset()), "empty set dims nothing"
# fewer than 3 hides: no dim
few = m.compute(rows[:2])
assert not few
print("OK")
