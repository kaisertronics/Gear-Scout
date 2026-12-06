"""Plain script: python3 tests/test_apollo_box_532.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.ua_licence import apollo_box_note, BOX_NOTE

assert apollo_box_note({"title": "Universal Audio Apollo Twin X Duo"}) == BOX_NOTE
assert apollo_box_note({"title": "UAD-2 Satellite Octo"}) == BOX_NOTE
assert apollo_box_note({"title": "apollo 8p thunderbolt"}) == BOX_NOTE
assert apollo_box_note({"title": "Neve 1073 preamp"}) is None
assert apollo_box_note({"title": "Apollo power cable"}) is None
assert apollo_box_note({"title": "Apollo flight case"}) is None
assert apollo_box_note({"title": "UAD plug-in software download"}) is None
assert apollo_box_note({"title": "UAD license only"}) is None
assert apollo_box_note({"title": "Apollonia speaker"}) is None
assert apollo_box_note({"title": None}) is None
assert apollo_box_note({}) is None
assert apollo_box_note(None) is None
assert apollo_box_note("Apollo") is None
print("ok")
