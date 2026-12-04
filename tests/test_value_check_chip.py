"""Value check chip: solid (8+ comps) / thin (3-7) / guess (<3); nothing when no data."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scrapers import comp_grade, enrich

enrich.value_key = lambda title: "k" if title else None
for n, word in ((12, "solid"), (8, "solid"), (7, "thin"), (3, "thin"), (2, "guess"), (0, "guess")):
    comp_grade._rows = lambda n=n: {"k": (n, 1.2, "2026-12-01T00:00:00")}
    got = comp_grade.value_check("Neve 1073")
    assert got and got[0] == word, (n, got)
comp_grade._rows = lambda: {}
assert comp_grade.value_check("Neve 1073") is None
comp_grade._rows = lambda: {"k": (None, None, None)}
assert comp_grade.value_check("Neve 1073") is None
assert comp_grade.value_check(None) is None
print("ok")
