from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price, url=None):
    return {"title": title, "price": price, "url": url or ("http://x/" + title.replace(" ", "") + str(price))}


def test_kind_of_la2a():
    assert HB.kind_of("Teletronix LA-2A leveling amplifier") == "la2a"
    assert HB.kind_of("Universal Audio LA2A") == "la2a"
    assert HB.kind_of("UA LA 2A compressor") == "la2a"
    assert HB.kind_of("Neumann U87 Ai") == "u87"


def test_clones_and_extras_excluded():
    for t in ["LA-2A style compressor", "LA2A clone", "WA-2A opto", "Stam Audio SA-2A LA-2A type",
              "LA-2A plugin", "LA-2A tube set", "LA-2A rack ears", "LA-2A manual", "LA-2A knobs"]:
        assert HB.kind_of(t) is None, t


def test_limits_and_budget():
    out = HB.select([row("Teletronix LA-2A", "$1,384"), row("LA-2A", "$1,500"),
                     row("Pair of LA-2A compressors", "$2,800"), row("LA2A matched pair", "$2,900")],
                    junk_fn=nojunk)
    d = {c["title"]: c["hunt"] for c in out["la2a"]}
    assert d["Teletronix LA-2A"]["in_budget"] is True and d["Teletronix LA-2A"]["limit"] == HB.LA2A_SINGLE
    assert d["LA-2A"]["in_budget"] is False
    assert d["Pair of LA-2A compressors"]["limit"] == HB.LA2A_PAIR and d["Pair of LA-2A compressors"]["in_budget"]
    assert d["LA2A matched pair"]["in_budget"] is False
    assert out["u87"] == [] and out["distressor"] == []


def test_junk_fn_drops():
    out = HB.select([row("Teletronix LA-2A", "$1,384")], junk_fn=lambda r: True)
    assert out == {"u87": [], "distressor": [], "la2a": [], "c1176": [], "eqp1a": []}


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
