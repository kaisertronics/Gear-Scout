from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def by_kind(rows):
    return {v["kind"]: v for v in rows}


def test_preamp_kinds():
    assert HB.value_kind("Neve 1073LB mic preamp") == "neve_pre"
    assert HB.value_kind("Neve 1073 DPA 2 channel") == "neve_pre"
    assert HB.value_kind("Neve Portico 5017") == "neve_pre"
    assert HB.value_kind("Neve 1272 preamp") == "neve_pre"
    assert HB.value_kind("API 3124+ 4 channel preamp") == "api_pre"
    assert HB.value_kind("API 312 mic pre") == "api_pre"
    assert HB.value_kind("Focusrite ISA 428 MKII") == "isa"
    assert HB.value_kind("Focusrite ISA One") == "isa"
    assert HB.value_kind("Focusrite ISA 220 Pre") == "isa"


def test_old_rows_unchanged_and_junk_out():
    assert HB.value_kind("Neve 1073 preamp module") == "neve"
    assert HB.value_kind("API 512c preamp 500 series") == "api"
    assert HB.value_kind("Universal Audio 610 preamp") == "ua"
    assert HB.value_kind("Focusrite Scarlett 2i2") is None
    assert HB.value_kind("Focusrite ISA 428 power supply") is None
    assert HB.value_kind("Neve 1073LB case") is None
    assert HB.value_kind("WTB Neve 1073LB") is None


def test_rows_median_low_high_singles_only():
    out = by_kind(HB.value_table_from([
        row("Neve 1073LB preamp", "$2,000"), row("Neve 1073 DPA", "$3,200"), row("Neve 1272 preamp", "$2,600"),
        row("Neve 1073LB pair", "$4,000"), row("Lot of 3 Neve 1073LB", "$6,000"),
        row("API 3124+ 4 channel", "$1,800"), row("API 3124+ preamp", "$2,000"),
        row("Focusrite ISA 428", "$500"), row("Focusrite ISA 428", "$500"), row("Focusrite ISA One", "$700"),
        row("Focusrite ISA 430 MKII", "$900")], junk_fn=nojunk))
    n = out["neve_pre"]
    assert (n["n"], n["median"], n["low"], n["high"]) == (3, 2600, 2000, 3200)
    a = out["api_pre"]
    assert (a["n"], a["median"], a["low"], a["high"]) == (2, 1900, 1800, 2000)
    i = out["isa"]
    assert (i["n"], i["median"], i["low"], i["high"]) == (3, 700, 500, 900)


def test_chip_label():
    table = [{"kind": "isa", "label": "x", "n": 6, "median": 700}]
    c = HB.typical_chip("Focusrite ISA One", 500, False, table)
    assert c and "Focusrite ISA" in c["text"]


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
