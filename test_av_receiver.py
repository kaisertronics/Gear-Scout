from scrapers.odd_gear import drop_odd_gear

junk = {"title": "Just listed, SONY  STR-DG720 Multi Channel AV Receiver with Calibration Microphone"}
junk2 = {"title": "Yamaha Home Theater Soundbar YAS-109"}
keep = [
    {"title": "Neumann U 87 Ai mt Large Diaphragm Multipattern Condenser Microphone"},
    {"title": "Universal Audio Apollo Twin DUO MKII Thunderbolt Audio Interface"},
    {"title": "Dangerous Music MONITOR ST Remote-Controlled Stereo Monitor Controller"},
]
out = drop_odd_gear([junk, junk2] + keep)
assert junk not in out and junk2 not in out, out
assert all(k in out for k in keep), out
assert len(drop_odd_gear([dict(junk, favorite=1)])) == 1
print("ok")
