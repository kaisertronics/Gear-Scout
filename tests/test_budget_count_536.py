"""Plain script: python3 tests/test_budget_count_536.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dashboard import _budget_count

assert _budget_count(None) == 0
assert _budget_count([]) == 0
rows = [
    {"price": 500}, {"price": 2000}, {"price": 499.99}, {"price": 2000.01},
    {"price": "$1,200"}, {"price": "abc"}, {"price": None}, {"title": "x"},
    {"price": True}, "not a dict", None,
]
assert _budget_count(rows) == 3, _budget_count(rows)
print("ok")
