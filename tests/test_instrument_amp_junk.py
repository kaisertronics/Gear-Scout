"""Instrument amps (bass/guitar amps, heads, cabs) are dropped as non-studio; studio gear stays."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scrapers import odd_gear

junk = [
    "Markbass Little Mark Tube 800 bass amplifier",
    "Ampeg SVT bass head",
    "Fender Deluxe guitar amp",
    "Vox AC30 combo amp",
    "Orange Rockerverb amp head",
    "Marshall 4x12 cabinet",
    "Mesa Boogie Rectifier guitar head",
    "Hartke 2x10 cab",
]
keep = [
    "Universal Audio 610-B tube mic preamp",
    "Neve Pre-73 Preamplifier",
    "Avalon VT-737sp",
    "Crown XLS power amp for monitors",
    "Behringer headphone amp HA400",
    "Radial JCR reamp box",
    "API 512c mic pre",
    "Neumann U87 Ai",
    "Focusrite ISA One",
    "Yamaha HS8 studio monitors pair",
    "Rupert Neve Portico II Channel",
    "Shure SM7B",
]
for t in junk:
    assert odd_gear.is_guitar_amp_gear({"title": t}), t
for t in keep:
    assert not odd_gear.is_guitar_amp_gear({"title": t}), t
assert not odd_gear.is_guitar_amp_gear({"title": ""})
print("ok")
