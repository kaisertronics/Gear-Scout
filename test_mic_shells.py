"""Empty mic bodies / shells are dropped from Home like other odd gear."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scrapers"))
from odd_gear import drop_odd_gear, is_mic_shell  # noqa: E402


def kept(title, **extra):
    return bool(drop_odd_gear([dict(title=title, **extra)]))


assert not kept("Neumann TLM-103 microphone body shell")
assert not kept("Neumann U87 empty shell")
assert not kept("AKG C414 housing only")
assert not kept("Neumann U67 no capsule")
assert kept("Neumann TLM-103 microphone body shell", favorite=True)
assert kept("Neumann TLM-103 microphone body shell", mic=True)
assert drop_odd_gear([{"title": "Neumann TLM-103 microphone body shell"}], wanted=lambda l: True)
assert kept("Neumann TLM-103 microphone")
assert kept("Neumann U87 with capsule")
assert not is_mic_shell({"title": None})
print("OK")
