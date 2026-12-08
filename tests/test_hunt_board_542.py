from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price, url=None):
    return {"title": title, "price": price, "url": url or ("http://x/" + title.replace(" ", "") + str(price))}


def sel(rows):
    return HB.select(rows, junk_fn=nojunk)


def test_kinds():
    assert HB.kind_of("Neumann U87 Ai") == "u87"
    assert HB.kind_of("Neumann U87ai microphone") == "u87"
    assert HB.kind_of("Neumann U 87") == "u87"
    assert HB.kind_of("Empirical Labs Distressor EL8") == "distressor"
    assert HB.kind_of("Neumann U87 style clone") is None
    assert HB.kind_of("Distressor plugin") is None
    assert HB.kind_of("Neumann TLM 103") is None


def test_sorted_cheapest_first_and_budget():
    out = sel([row("Neumann U87 Ai", "$2,200"), row("Neumann U87", "$950"), row("Neumann U87ai", "$1,400")])
    assert [c["hunt"]["price"] for c in out["u87"]] == [950, 1400, 2200]
    assert [c["hunt"]["in_budget"] for c in out["u87"]] == [True, False, False]
    assert out["distressor"] == []


def test_distressor_single_and_pair_limits():
    out = sel([row("Empirical Labs Distressor", "$1,300"), row("Distressor EL8", "$1,350"),
               row("Pair of Distressors", "$2,400"), row("Distressor matched pair", "$2,500")])
    d = {c["title"]: c["hunt"] for c in out["distressor"]}
    assert d["Empirical Labs Distressor"]["in_budget"] is True
    assert d["Distressor EL8"]["in_budget"] is False
    assert d["Pair of Distressors"]["in_budget"] is True and d["Pair of Distressors"]["limit"] == 2400
    assert d["Distressor matched pair"]["in_budget"] is False


def test_lots_prices_and_dupes_dropped():
    out = sel([row("Neumann U87 lot of 3", "$1,000"), row("Neumann U87", "$50"), row("Neumann U87", None),
               row("Neumann U87", "$9,000"), row("Neumann U87 Ai", "$1,000", "http://a"),
               row("Neumann U87 Ai", "$1,000", "http://b")])
    assert len(out["u87"]) == 1


def test_junk_filter_applied():
    out = HB.select([row("Neumann U87", "$1,000")], junk_fn=lambda r: True)
    assert all(v == [] for v in out.values()) and "u87" in out


def test_input_not_mutated_and_empty():
    r = row("Neumann U87", "$1,000")
    sel([r])
    assert "hunt" not in r
    empty = {"u87": [], "distressor": [], "la2a": [], "c1176": [], "eqp1a": []}
    for r in (HB.select([], junk_fn=nojunk), HB.select(None, junk_fn=nojunk)):
        assert all(v == [] for v in r.values()) and set(empty) <= set(r)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
