"""Plain script: python3 tests/test_lot_prefix_533.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.enrich import is_lot

assert is_lot("Just listed, 4 Microphones- 2 SHURE ... and 2 Sony Cardioid")
assert is_lot("Price drop, 3 Neumann KM184 mics")
assert is_lot("Just listed, pair of KM184")
assert not is_lot("Just listed, Neumann U87 Ai")
assert not is_lot("Just listed: Neumann U87 Ai")
assert not is_lot("")
assert not is_lot(None)
print("ok")
