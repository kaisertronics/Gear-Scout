from scrapers.odd_gear import drop_odd_gear

outbox = {"title": "Elektron Outbox CV output box"}
neve = {"title": "Neve 1073 preamp"}
apollo = {"title": "Universal Audio Apollo Twin"}
euro = {"title": "Doepfer A-110 VCO Eurorack module"}
wanted_item = {"title": "Eurorack CV/gate interface", "wanted": ["cv gate interface"]}
mic_item = {"title": "Modular synth mic", "mic": "u87"}

out = drop_odd_gear([outbox, neve, apollo, euro, wanted_item, mic_item], lambda l: bool(l.get("wanted")))
assert outbox not in out
assert euro not in out
assert neve in out and apollo in out
assert wanted_item in out
assert mic_item in out
assert drop_odd_gear([outbox]) == []
print("odd_gear OK")
