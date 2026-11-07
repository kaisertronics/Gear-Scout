from scrapers.wanted_ads import is_gear_title

assert not is_gear_title("New in the Box Sealed Reel to Reel Audio Tapes")
assert not is_gear_title("Blank cassettes lot of 20")
assert is_gear_title("Tascam 388 reel to reel tape machine")
assert is_gear_title("Studer A810 recorder")
assert is_gear_title("Neumann U87 microphone")
print("ok")
