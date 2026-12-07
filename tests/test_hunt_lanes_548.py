from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_kind_of_new_lanes():
    for t in ["UREI 1176LN limiter", "Universal Audio 1176 Rev A", "1176 rev D blackface"]:
        assert HB.kind_of(t) == "c1176", t
    for t in ["Pultec EQP-1A", "Pulse Techniques EQP1A", "EQP 1A tube equalizer"]:
        assert HB.kind_of(t) == "eqp1a", t
    assert HB.kind_of("Teletronix LA-2A") == "la2a"


def test_exclusions():
    for t in ["1176 style compressor", "1176 clone", "1176 plugin", "1176 emulation", "1176 software",
              "1176 manual", "1176 knobs", "1176 power supply", "Price $1176 mic"]:
        assert HB.kind_of(t) is None, t
    for t in ["EQP-1A clone", "EQP-1A style", "Pultec EQP-1A plugin", "EQP-1A software",
              "EQP-1A manual", "EQP-1A knobs", "EQP-1A power supply", "EQP-1A emulation"]:
        assert HB.kind_of(t) is None, t


def test_limits_and_budget():
    out = HB.select([row("UREI 1176LN", "$950"), row("UA 1176", "$1,100"),
                     row("Pair of 1176 compressors", "$2,000"),
                     row("Pultec EQP-1A", "$1,200"), row("EQP-1A", "$1,300"),
                     row("EQP-1A matched pair", "$2,500")], junk_fn=nojunk)
    c = {x["title"]: x["hunt"] for x in out["c1176"]}
    assert c["UREI 1176LN"]["in_budget"] and c["UREI 1176LN"]["limit"] == HB.C1176_SINGLE == 1000
    assert c["UA 1176"]["in_budget"] is False
    assert c["Pair of 1176 compressors"]["limit"] == HB.C1176_PAIR == 2000 and c["Pair of 1176 compressors"]["in_budget"]
    e = {x["title"]: x["hunt"] for x in out["eqp1a"]}
    assert e["Pultec EQP-1A"]["in_budget"] and e["Pultec EQP-1A"]["limit"] == HB.EQP_SINGLE == 1200
    assert e["EQP-1A"]["in_budget"] is False
    assert e["EQP-1A matched pair"]["limit"] == HB.EQP_PAIR == 2400 and e["EQP-1A matched pair"]["in_budget"] is False
    assert out["u87"] == [] and out["distressor"] == [] and out["la2a"] == []


def test_existing_lanes_still_work():
    out = HB.select([row("Neumann U87 Ai", "$900"), row("Distressor", "$1,000"), row("LA-2A", "$1,300")],
                    junk_fn=nojunk)
    assert len(out["u87"]) == 1 and len(out["distressor"]) == 1 and len(out["la2a"]) == 1


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
