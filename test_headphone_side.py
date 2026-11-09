"""Headphone amps and single studio speakers are dropped from Home like other odd gear."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scrapers"))
from odd_gear import drop_odd_gear, is_headphone_or_single_speaker  # noqa: E402


def kept(title, **extra):
    return bool(drop_odd_gear([dict(title=title, **extra)]))


assert not kept("Bottlehead Crack headphone amp bundle with speedball")
assert not kept("Avantone MixCube single speaker")
assert not kept("Avantone Mix Cube passive")
assert not kept("Schiit headphone amplifier")
assert kept("Bottlehead Crack headphone amp bundle", favorite=True)
assert kept("Bottlehead Crack headphone amp bundle", mic=True)
assert drop_odd_gear([{"title": "Avantone MixCube single speaker"}], wanted=lambda l: True)
assert kept("Neve 1073 preamp")
assert kept("Avantone MixCube pair")
assert kept("Avantone MixCube Pr black")
assert kept("2x Avantone MixCube")
assert kept("Yamaha NS10 pair")
assert kept("Grace Design m101 mic preamp")
assert not is_headphone_or_single_speaker({"title": None})
print("ok")
