from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def by_kind(rows):
    return {v["kind"]: v for v in rows}


def test_value_kind():
    assert HB.value_kind("Ward Beck M446 module") == "wardbeck"
    assert HB.value_kind("API 512c preamp 500 series") == "api"
    assert HB.value_kind("Neve 1073 preamp module") == "neve"
    assert HB.value_kind("Neve 1084 module rack") == "neve"
    assert HB.value_kind("Neve 31102 EQ module") == "neve"
    assert HB.value_kind("Neve BCM10 module") == "neve"
    assert HB.value_kind("Shure SM57") is None


def test_median_low_high_count():
    out = by_kind(HB.value_table_from([
        row("Ward Beck M446 module", "$900"), row("Ward Beck console module", "$600"),
        row("Ward Beck preamp", "$1,400"),
        row("Neve 1073 preamp", "$2,000"), row("Neve 1084 module", "$3,000")], junk_fn=nojunk))
    w = out["wardbeck"]
    assert (w["n"], w["median"], w["low"], w["high"]) == (3, 900, 600, 1400)
    n = out["neve"]
    assert (n["n"], n["median"], n["low"], n["high"]) == (2, 2500, 2000, 3000)
    assert out["api"]["n"] == 0 and out["api"]["median"] is None


def test_skips_pairs_lots_dupes_and_bad_prices():
    out = by_kind(HB.value_table_from([
        row("Ward Beck M446 module", "$900"), row("Ward Beck M446 module", "$900"),
        row("Ward Beck M446 pair", "$1,800"), row("Lot of 4 Ward Beck modules", "$3,000"),
        row("Ward Beck cable", "$300"), row("Ward Beck module", "$50"), row("Ward Beck module x", None),
        row("WTB Ward Beck", "$500")], junk_fn=nojunk))
    w = out["wardbeck"]
    assert (w["n"], w["median"]) == (1, 900)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
