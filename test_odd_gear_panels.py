from scrapers.odd_gear import is_mic_accessory, drop_odd_gear

for t in ("SE Electronics Reflexion Filter X", "sE Reflexion Filter Pro", "Portable Vocal Booth",
          "Isolation Shield for mic", "Vocal shield stand mount"):
    assert is_mic_accessory({"title": t}), t
for t in ("SE Electronics SE2200 condenser microphone", "Neumann U87 mic", "Shure SM7B", "", None):
    assert not is_mic_accessory({"title": t}), t

filt = {"title": "SE Electronics Reflexion Filter X"}
mic = {"title": "SE Electronics SE2200 condenser microphone"}
assert drop_odd_gear([filt, mic]) == [mic]
# a Telex term naming it, or a star, keeps it
assert drop_odd_gear([filt], wanted=lambda l: True) == [filt]
assert drop_odd_gear([dict(filt, favorite=1)]) == [dict(filt, favorite=1)]
assert drop_odd_gear([]) == []
print("ok")
