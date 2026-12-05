"""Plain script: python3 tests/test_arrival_checklist_484.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.arrival_checklist import checklist, checklist_text

lines = checklist()
assert len(lines) == 5, lines
joined = " ".join(lines).lower()
for word in ("photograph", "power-on", "knob", "serial", "return window"):
    assert word in joined, word
lines.append("x")
assert len(checklist()) == 5  # returns a copy

t = checklist_text("Neve 1073 preamp")
assert t.startswith("Arrival checklist - Neve 1073 preamp\n1. "), t
assert t.count("\n") == 5
assert checklist_text().split("\n")[0] == "Arrival checklist"
assert checklist_text(None).split("\n")[0] == "Arrival checklist"
print("ok")
