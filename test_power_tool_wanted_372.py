from scrapers.odd_gear import drop_odd_gear

saw = {"title": "Powermatic Table Saw M: PM1000"}
pre = {"title": "dbx 286s Microphone Preamp Processor"}
out = drop_odd_gear([saw, pre], wanted=lambda l: True)
assert saw not in out and pre in out
# starred saw is kept (owner's choice)
assert drop_odd_gear([dict(saw, favorite=1)], wanted=lambda l: True)
print("ok")
