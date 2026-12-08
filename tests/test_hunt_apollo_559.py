from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_apollo_matches():
    for t in ["Universal Audio Apollo Twin X Duo", "UA Apollo Twin X Quad Thunderbolt 3",
              "Apollo x8p Thunderbolt interface", "Universal Audio Apollo X8P", "Apollo Twin-X Duo Heritage Edition"]:
        assert HB.kind_of(t) == "apollo", t


def test_apollo_accessories_and_others_excluded():
    for t in ["Apollo Twin X power supply", "Apollo x8p rack ears", "Apollo Twin X case", "Apollo x8p Thunderbolt cable",
              "Apollo Twin X for parts", "Apollo x8p wanted", "WTB Apollo Twin X", "Apollo Twin MkII Duo",
              "Apollo x6 interface", "Apollo Twin X software plugin bundle", "Apollo x8p not working"]:
        assert HB.kind_of(t) is None, t


def test_apollo_select_cheapest_no_budget():
    out = HB.select([row("Apollo Twin X Duo", "$700"), row("Apollo x8p", "$1,300"),
                     row("Apollo Twin X Quad", "$900")], junk_fn=nojunk)
    a = out["apollo"]
    assert [x["hunt"]["price"] for x in a] == [700, 900, 1300]
    assert all(x["hunt"]["limit"] is None and x["hunt"]["in_budget"] is None for x in a)
    assert out["u87"] == [] and out["sonyc"] == [] and out["wiring"] == []


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
