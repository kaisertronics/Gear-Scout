"""Plain script: python3 tests/test_zero_price_474.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.zero_price import is_placeholder_price as z

for p in ("$0", "0", "$0.00", " $ 0 ", "0.00", "$000", "USD 0", 0, 0.0):
    assert z(p), p
for p in ("$1", "$500", "$1,200", "$10", "$0.50", "~$110", "C$0", "free", "", None, "abc", 5, True):
    assert not z(p), p
print("ok")
