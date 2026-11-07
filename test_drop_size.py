from scrapers.price_drops import drop_text

assert drop_text("$1,050", "$1,200") == "down $150 (12%)"
assert drop_text("$1,050", "$1,200.00") == "down $150 (12%)"
assert drop_text("$1,049.40", "$1,200.00") == "down $151 (13%)"
assert drop_text("$1,200", "$1,200") == ""
assert drop_text("$1,300", "$1,200") == ""
assert drop_text("call", "$1,200") == ""
assert drop_text("$1,000", "n/a") == ""
assert drop_text("", "") == ""
assert drop_text(None, "$1,200") == ""
print("ok")
