from scrapers.enrich import is_not_audio, is_accessory_only

for t in ("Meta Vanguard AI", "Meta Vanguard AI Glasses", "Ray-Ban Meta", "Smart Glasses", "Oakley Meta HSTN"):
    assert is_not_audio(t), t

for t in ("Vanguard V13 Condenser Microphone", "Vanguard V13 mic", "Vanguard V1 microphone"):
    assert not is_not_audio(t), t
    assert not is_accessory_only(t), t

for t in ("Nice item", "For sale", "Great deal"):
    assert is_accessory_only(t), t

for t in ("Neumann U87", "Distressor", "Telefunken ELA M 251", "Vanguard V13 mic", "Neve 1073"):
    assert not is_accessory_only(t), t

print("OK")
