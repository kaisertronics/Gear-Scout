"""Headphones get a model key so repeats fold into "+N more"."""
from scrapers.enrich import model_key

a = model_key("Focal Spirit Pro Studio Headphones")
b = model_key("FOCAL Spirit Professional closed-back headphones, like new")
assert a and a == b == "focal:spiritpro", (a, b)

s = model_key("Sennheiser HD 800 S Reference Headphones")
assert s == "sennheiser:hd800s" and s != a, s
assert model_key("Sennheiser HD800S") == s
assert model_key("Sennheiser HD 800") == "sennheiser:hd800"
assert model_key("Sennheiser HD-600") == model_key("Sennheiser HD600") == "sennheiser:hd600"
assert model_key("Sennheiser HD 650") == "sennheiser:hd650"
assert model_key("Focal Clear MG") == "focal:clear"
assert model_key("Focal Elex") == "focal:elex"
print("ok")
