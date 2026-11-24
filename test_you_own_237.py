from scrapers.own_match import owned_model_keys, owns

bought = [{"status": "bought", "title": "Neumann U87 Ai"}]
k = owned_model_keys(bought)
assert owns("Neumann U87 Ai Condenser", k)
assert not owns("Neumann TLM 103", k)
assert not owns("Neumann U87 Ai Condenser", owned_model_keys([{"status": "sold", "title": "Neumann U87 Ai"}]))
assert not owns("Neumann U87 Ai Condenser", owned_model_keys([]))
assert not owns("Neumann microphone", owned_model_keys([{"status": "bought", "title": "Neumann mic"}]))
assert not owns(None, k)
print("OK")
