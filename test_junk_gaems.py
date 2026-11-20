from scrapers.enrich import is_not_audio

assert is_not_audio("Gaems Vanguard Personal Gaming Environment")
assert not is_not_audio("Vanguard V13 Large Diaphragm Condenser Microphone")
assert not is_not_audio("Avalon VT 737 sp")
print("ok")
