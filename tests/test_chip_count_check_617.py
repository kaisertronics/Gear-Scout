"""Plain script: python3 tests/test_chip_count_check_617.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.chip_count_check import count_chips

html = (
    '<div class="listing-card"><span class="flag">in your usual range</span></div>'
    '<div data-ship="x" class="listing-card price-dim"><span class="flag">other</span></div>'
    '<div class="listing-card is-deal"><span class="flag" title="t">in your usual range</span></div>'
)
assert count_chips(html) == (2, 3)
assert count_chips("") == (0, 0)
assert count_chips('<div class="listing-card"></div>') == (0, 1)
assert count_chips('<div class="listing-cardx"></div>') == (0, 0)
print("ok")
