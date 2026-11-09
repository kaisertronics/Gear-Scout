from scrapers.telex_tag import needs_tag

assert needs_tag({"title": "Hosa DTP-805", "comp": {"ref": "$45"}, "wanted": ["hosa"]}) is True
assert needs_tag({"title": "Mic", "comp": {"ref": "$900"}, "wanted": ["mic"]}) is False
assert needs_tag({"title": "Cable", "comp": {"ref": "$45"}, "wanted": []}) is False
assert needs_tag({"title": "Cable", "comp": {"ref": "$45"}}) is False
assert needs_tag({"title": "X", "comp": {"ref": "n/a"}, "wanted": ["x"]}) is False
assert needs_tag({"title": "X", "comp": None, "wanted": ["x"]}) is False
print("telex_tag tests passed")
