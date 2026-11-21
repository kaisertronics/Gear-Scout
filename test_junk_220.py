from scrapers.enrich import is_not_audio

for t in ("Vanguard ManaBloc Modular Manifold Plumbing System", "PEX Manifold 8 port", "Hydronic Radiant Heat Boiler"):
    assert is_not_audio(t), t

for t in ("Vanguard V13 gen2 Tube Condenser Microphone (Demo / Open Box)",
          "Neumann M149 Tube Multi-Pattern Large Diaphragm"):
    assert not is_not_audio(t), t

print("OK")
