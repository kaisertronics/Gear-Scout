from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price, url=None):
    return {"title": title, "price": price, "url": url or ("http://x/" + title.replace(" ", "") + str(price))}


def sel(rows):
    return HB.select(rows, junk_fn=nojunk)


def test_second_cheapest_is_backup_with_gap():
    out = sel([row("Neumann U87 Ai", "$1,400"), row("Neumann U87", "$950"), row("Neumann U87ai", "$2,200")])
    hs = [c["hunt"] for c in out["u87"]]
    assert not hs[0].get("backup")
    assert hs[1]["backup"] is True and hs[1]["backup_gap"] == 450
    assert not hs[2].get("backup")


def test_each_model_has_its_own_backup():
    out = sel([row("Neumann U87", "$900"), row("Neumann U87 Ai", "$1,000"),
               row("Empirical Labs Distressor", "$1,100"), row("Distressor EL8", "$1,250")])
    assert out["u87"][1]["hunt"]["backup_gap"] == 100
    assert out["distressor"][1]["hunt"]["backup_gap"] == 150


def test_single_ad_has_no_backup():
    out = sel([row("Neumann U87", "$900")])
    assert not out["u87"][0]["hunt"].get("backup")


def test_pairs_not_compared_with_singles():
    out = sel([row("Distressor", "$1,000"), row("Pair of Distressors", "$2,000"), row("Distressor EL8", "$1,200")])
    d = {c["title"]: c["hunt"] for c in out["distressor"]}
    assert d["Distressor EL8"]["backup_gap"] == 200
    assert not d["Pair of Distressors"].get("backup")


def test_same_price_gap_zero():
    out = sel([row("Neumann U87", "$1,000", "http://a"), row("Neumann U87 Ai", "$1,000", "http://b")])
    assert out["u87"][1]["hunt"]["backup_gap"] == 0


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
