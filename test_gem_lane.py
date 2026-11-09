from scrapers.gem_lane import is_gem_title, pick

assert is_gem_title("Neumann TLM 103 microphone")
assert is_gem_title("Warm Audio WA73 mic pre")
assert is_gem_title("Neve 1073 preamp")
assert not is_gem_title("XLR cable for mic")
assert not is_gem_title("Shock mount for U87")
assert not is_gem_title("Neve 1073 preamp for parts")
assert not is_gem_title("WTB: mic preamp")
assert not is_gem_title("Fender Stratocaster guitar")
assert not is_gem_title(None)
assert not is_gem_title("Silver TLM103 Neumann Wired Condenser Microphone Matte US STOCK")  # generic knockoff

VAL = {"Gem": 800, "Over": 1200, "Meh": 600, "Old": 800}


def value_of(t):
    for k, v in VAL.items():
        if k in t:
            return v
    return None


rows = [
    {"url": "fresh", "title": "Gem condenser microphone", "price": "$400"},        # 50% under, <$500: shown
    {"url": "over", "title": "Over condenser microphone", "price": "$600"},        # 50% under but over $500
    {"url": "meh", "title": "Meh tube mic", "price": "$450"},                      # only 25% under
    {"url": "case", "title": "Gem microphone case", "price": "$100"},              # accessory
    {"url": "none", "title": "Unknown mic", "price": "$100"},                      # no used value
    {"url": "thin", "title": "Gem ribbon mic", "price": "$300"},                   # value not trusted
]
got = pick(rows, value_of, lambda t: "ribbon" not in t)
assert [r["url"] for r in got] == ["fresh"], got
assert got[0]["lane"]["pct"] == 50 and got[0]["lane"]["cost"] == 400

# Old ads: the lane itself never reads age; Home drops them with freshness.py + the age check.
# Prove the Home wiring keeps that rule (source check, no database needed).
src = open("dashboard.py").read() if __import__("os").path.exists("dashboard.py") else ""
if src:
    assert "gem_lane" in src and "FEED_RECENT_DAYS" in src.split("gem_lane as _GL")[1][:400]
    assert '"gem_lane"' in src
print("ok")
