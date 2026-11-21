from scrapers.enrich import model_key, parse_price
from scrapers.home_new_filter import one_card_per_model, spacing_proof_key

A = "United Studio Technologies UT Twin87"
B = "UT Twin 87 United Studio Technologies"
assert spacing_proof_key(model_key, A), "Twin87 gave no key"
assert spacing_proof_key(model_key, A) == spacing_proof_key(model_key, B), (
    spacing_proof_key(model_key, A), spacing_proof_key(model_key, B))
assert spacing_proof_key(model_key, "Neumann U87") == spacing_proof_key(model_key, "Neumann U 87")
assert spacing_proof_key(model_key, "UT Twin 87") != spacing_proof_key(model_key, "Neumann U87")


def card(t, p):
    return {"title": t, "price": p}


a, b = card(A, "$300"), card(B, "$350")
res = one_card_per_model([("new", [a, b], [])], model_key, lambda l: parse_price(l.get("price")))
kept, stacks = res["new"]
assert kept == [a], kept
assert sum(len(s.get("rows", [])) for s in stacks) == 1, stacks

t1, u1 = card("UT Twin 87", "$300"), card("Neumann U87 Ai", "$1500")
res = one_card_per_model([("new", [t1, u1], [])], model_key, lambda l: parse_price(l.get("price")))
assert res["new"][0] == [t1, u1], res["new"][0]
print("OK")
