from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price):
    return {"title": title, "price": price, "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_value_kind_wiring():
    assert HB.value_kind("Bittree 48 point patchbay TT") == "patchbay"
    assert HB.value_kind("ADC patch bay 96 point audio") == "patchbay"
    assert HB.value_kind("Whirlwind 16 channel studio snake 100 ft") == "snake"
    assert HB.value_kind("Mogami 24 channel multicore stage box 50 ft") == "snake"
    assert HB.value_kind("Neve 1073 preamp") == "neve"
    assert HB.value_kind("Ward Beck M446 module") == "wardbeck"
    assert HB.value_kind("Middle Atlantic rack rails audio") is None
    assert HB.value_kind("Guitar pedalboard patch bay") is None


def test_value_table_rows_wiring():
    rows = [row("Bittree 48 point patchbay", "$100"), row("Bittree 48 point patchbay B", "$140"),
            row("ADC patch bay 96 point audio", "$200"),
            row("Whirlwind 16 channel studio snake 100 ft", "$180"),
            row("Mogami 24 channel multicore stage box 50 ft", "$300"),
            row("Studio snake lot of 3", "$90"), row("Patch bay parts", "$50"),
            row("Neve 1073 preamp", "$2,000")]
    t = {r["kind"]: r for r in HB.value_table_from(rows, junk_fn=nojunk)}
    assert t["patchbay"]["n"] == 3 and t["patchbay"]["median"] == 140 and t["patchbay"]["low"] == 100
    assert t["snake"]["n"] == 2 and t["snake"]["median"] == 240
    assert t["neve"]["n"] == 1
    assert [r["kind"] for r in HB.value_table_from([], junk_fn=nojunk)][-2:] == ["patchbay", "snake"]


def test_typical_chip_wiring():
    table = [{"kind": "patchbay", "label": "x", "n": 6, "median": 200, "low": 80, "high": 400}]
    c = HB.typical_chip("Bittree 48 point patchbay", 100, False, table)
    assert c and c["pct"] == 50 and "patch bay" in c["text"]
    assert HB.typical_chip("Bittree 48 point patchbay", 100, False, [dict(table[0], n=2)]) is None


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
