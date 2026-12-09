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


def test_apollo_and_ua_kinds():
    for t in ("Universal Audio Apollo Twin X Duo", "UA Apollo Twin MKII", "Apollo Solo Thunderbolt",
              "Apollo x6 interface", "Apollo x16", "Apollo Arrow", "Apollo x4"):
        assert HB.value_kind(t) == "apollo", t
    for t in ("Universal Audio 610", "UA 2-610 preamp", "Universal Audio LA-610 MK2", "UA 4-710d",
              "Universal Audio Solo 610", "UA Solo 110", "Universal Audio 6176", "UA 1176LN",
              "Teletronix 1176LN"):
        assert HB.value_kind(t) == "ua", t
    for t in ("Apollo Twin cable", "Apollo x8 rack ears", "UAD Apollo plugin bundle", "Apollo 11 poster"):
        assert HB.value_kind(t) is None, t
    for t in ("UAD 1176 plugin software", "Universal Audio 610 plug-in", "UA 610 case", "Soundcraft 610 mixer",
              "1176 style compressor clone", "Universal Audio UAD-2 Satellite"):
        assert HB.value_kind(t) is None, t


def test_apollo_ua_table_rows_pairs_and_software():
    out = by_kind(HB.value_table_from([
        row("Universal Audio Apollo Twin X Duo", "$600"), row("Apollo x6", "$1,100"),
        row("Apollo Twin X Quad", "$800"),
        row("Apollo x8 pair", "$2,000"), row("Apollo Twin plugin bundle", "$200"),
        row("Universal Audio 610 preamp", "$1,200"), row("UA 2-610", "$1,600"),
        row("Pair of UA 610 preamps", "$2,400"), row("UAD 1176 plugin software", "$300"),
        row("UA 610 case", "$150")], junk_fn=nojunk))
    a = out["apollo"]
    assert (a["n"], a["median"], a["low"], a["high"]) == (3, 800, 600, 1100)
    u = out["ua"]
    assert (u["n"], u["median"]) == (2, 1400)


def test_chip_labels_for_new_kinds():
    table = [{"kind": "apollo", "label": "x", "n": 6, "median": 800},
             {"kind": "ua", "label": "y", "n": 6, "median": 1400}]
    c = HB.typical_chip("Apollo Twin X Duo", 600, False, table)
    assert c and "Apollo interface" in c["text"] and c["pct"] == 25
    c = HB.typical_chip("UA 2-610", 1000, False, table)
    assert c and "UA module" in c["text"]
    assert HB.typical_chip("UA 2-610 pair", 1000, True, table) is None


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
