from scrapers import hunt_board as HB


def nojunk(r):
    return False


def row(title, price, desc="", src="Craigslist - Nashville"):
    return {"title": title, "price": price, "description": desc, "source_name": src,
            "url": "http://x/" + title.replace(" ", "") + str(price)}


def test_console_titles():
    for t in ["SSL 4000 G series console", "Neve 8068 console", "API Legacy console", "Trident Series 80 console",
              "Trident 80B desk", "API 1608 console"]:
        assert HB.kind_of(t) == "console", t


def test_exclusions():
    for t in ["Mackie 32x8 console", "Neve 1073 preamp", "API 500 series lunchbox", "SSL 16 channel summing mixer rack",
              "Neve 8816 summing", "SSL Nucleus console", "Behringer console", "API 512c module"]:
        assert HB.kind_of(t) != "console", t


def test_labor_words():
    assert HB.has_labor({"title": "SSL 4000 console", "description": "Studio closing, must sell"})
    assert HB.has_labor({"title": "Neve console", "description": "I will deliver and help with install"})
    assert HB.has_labor({"title": "API Legacy console", "description": "moving, need gone"})
    assert not HB.has_labor({"title": "SSL 4000 console", "description": "pickup only, works great"})
    assert not HB.has_labor({"title": "SSL 4000 console", "description": "no delivery, cash"})
    assert not HB.has_labor({"title": "SSL 4000 console", "description": "motorized moving faders"})


def test_select_filters_and_sorts():
    out = HB.select([
        row("SSL 4000 G console", "$3,000", "free delivery"),
        row("Neve 8068 console", "$2,500", "studio closing"),
        row("API Legacy console", "$3,500", "can install"),
        row("Trident 80B console", "$2,000", "pickup only"),
        row("Mackie 32x8 console", "$900", "will deliver"),
        row("Neve console ebay", "$2,000", "will deliver", src="eBay"),
    ], junk_fn=nojunk)
    c = out["console"]
    assert [x["title"] for x in c] == ["Neve 8068 console", "SSL 4000 G console", "API Legacy console"]
    assert all(x["hunt"]["limit"] == HB.CONSOLE_LINE == 3200 for x in c)
    assert [x["hunt"]["in_budget"] for x in c] == [True, True, False]
    assert out["u87"] == [] and out["la2a"] == []


def test_existing_lanes_still_work():
    out = HB.select([row("Neumann U87 Ai", "$900"), row("Distressor", "$1,000"), row("LA-2A", "$1,300")],
                    junk_fn=nojunk)
    assert len(out["u87"]) == 1 and len(out["distressor"]) == 1 and len(out["la2a"]) == 1


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
