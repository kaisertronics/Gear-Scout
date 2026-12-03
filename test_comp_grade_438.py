"""Show-time check: comp trust grade A/B/C and the weak-comp chip."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if os.path.isdir("/app/scrapers"):
    sys.path.insert(0, "/app")
from scrapers import comp_grade as cg

assert cg.grade(12, 1.3, 2) == "A"
assert cg.grade(12, 1.3, 12) == "B"
assert cg.grade(2, 1.3, 2) == "B"
assert cg.grade(2, 1.3, 12) == "C"
assert cg.grade(12, 3.0, 2) == "C"
assert cg.grade(1, 2.2, 3) == "C"
assert cg.grade(None, None, None) == "B"
assert cg.grade(10, None, None) == "A"
assert "only 2" in cg.reasons(2, 1.3, 12) and "12 days" in cg.reasons(2, 1.3, 12)
assert cg.reasons(10, 1.2, 1) == ""

# lookup fails safe: unknown / empty titles give no note
assert cg.weak_note(None) == ""
assert cg.weak_note("zzzz nothing here 99") == ""

# lookup with stored data
cg._cache.update(at=10 ** 12, rows={"neumann:u87": (1, 3.2, "2020-01-01T00:00:00+00:00"),
                                     "shure:sm7b": (20, 1.2, None)})
assert "Weak comparison" in cg.weak_note("Neumann U87 microphone")
assert cg.weak_note("Shure SM7B microphone") == ""
print("ok")
