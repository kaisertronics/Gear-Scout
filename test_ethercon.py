from scrapers.enrich import is_not_audio

assert is_not_audio("Neutrik NE8FDP-8 Ethercon Connector")
assert is_not_audio("Neutrik D-NE8FDP RJ45 Connector")
assert not is_not_audio("Behringer X32 digital mixer with Ethercon")
for t in ["Neumann U87 Ai", "Universal Audio Apollo x8p", "API 512c preamp", "Distressor EL8"]:
    assert not is_not_audio(t), t
print("ok")
