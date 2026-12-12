"""Reel-to-reel / tape machines / cassette decks are dropped from Home like other odd gear; mics stay."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from odd_gear import drop_odd_gear, is_tape_machine  # noqa: E402


def kept(title, **extra):
    return bool(drop_odd_gear([dict(title=title, **extra)]))


STUDER = "Studer ReVox C274 reel-to-reel"
assert is_tape_machine({"title": STUDER})
assert not kept(STUDER)
assert not kept("Teac A-3340S reel to reel tape recorder")
assert not kept("Studer A807 2-track")
assert not kept("Revox B77 MKII")
assert not kept("Nakamichi cassette deck")
assert not kept("Tascam 424 tape machine")
assert kept(STUDER, favorite=True)
assert kept(STUDER, mic=True)
assert drop_odd_gear([{"title": STUDER}], wanted=lambda l: True)
assert kept("Neumann U87 Ai Large Diaphragm Condenser Microphone")
assert kept("Ampex 456 tape mic")
assert kept("Studer 962 mixer")
assert kept("Royer R-121 Studio Ribbon Microphone")
assert not is_tape_machine({"title": None})
print("ok")
