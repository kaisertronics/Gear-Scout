"""Item 246: summing / monitor-controller tag (tag only)."""
from scrapers.odd_gear import summing_tag, SUMMING_TAG

yes = [
    "Dangerous Music 2-Bus LT summing mixer",
    "Dangerous 2-Bus analog summing",
    "Dangerous Music D-Box monitor controller",
    "Dangerous Music Monitor ST",
    "Dangerous Music Monitor SR",
    "Dangerous Music Liaison",
    "Neve 8816 summing mixer",
    "Neve 5059 Satellite summing",
    "Neve 8804 Dual Mono 16-channel summing",
    "Neve monitor controller",
    "Neve Monitor Section 5059",
]
no = [
    "Neve 1073 preamp",
    "Neve 1073 DPD",
    "Neve 511 module",
    "Dangerous Music Compressor",
    "Dangerous Music BAX EQ",
    "Mackie summing mixer",
    "Presonus monitor controller",
    "SSL 2-Bus compressor",
    "",
]
for t in yes:
    assert summing_tag({"title": t}) == SUMMING_TAG, t
for t in no:
    assert summing_tag({"title": t}) == "", t
assert summing_tag({}) == "" and summing_tag({"title": None}) == ""
print("ok")
