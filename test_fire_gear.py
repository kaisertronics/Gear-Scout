from scrapers.enrich import is_not_audio

assert is_not_audio("Lot Of 5 Vintage Vanguard Protection System V-2, Windup Fire Detection")
assert is_not_audio("Vintage fire alarm bell")
assert is_not_audio("Smoke detector lot")
assert not is_not_audio("Vanguard V13 microphone")
print("ok")
