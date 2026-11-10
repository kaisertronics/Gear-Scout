from scrapers.reposts import drop_across_strips


def ad(t, p, u):
    return {"title": t, "price": p, "url": u}


def run():
    ctx = {
        "new": [ad("Neve 1073 preamp", "$1500", "http://a/1")],
        "hot": [ad("Neve 1073 preamp", "$1500", "http://a/1"),      # same url
                ad("Shure SM7B mic", "$250", "http://a/2")],
        "motivated": [ad("Shure SM7B mic", "$250", "http://b/9"),   # same title+price
                      ad("Distinct Compressor", "$400", "http://a/3")],
        "gem_lane": [{"rows": [ad("Neve 1073 preamp", "$1500", "http://a/1")]},
                     ad("Distinct Compressor", "$400", "http://c/3"),
                     ad("Other Thing Unique", "$300", "http://a/4")],
        "mods": [ad("Neve 1073 preamp", "$1500", "http://a/1")],
        "notalist": "x",
    }
    out = drop_across_strips(ctx)
    assert len(out["new"]) == 1
    assert [l["url"] for l in out["hot"]] == ["http://a/2"], out["hot"]
    assert [l["url"] for l in out["motivated"]] == ["http://a/3"], out["motivated"]
    assert len(out["gem_lane"]) == 2 and "rows" in out["gem_lane"][0]
    assert out["gem_lane"][1]["url"] == "http://a/4"
    assert len(out["mods"]) == 1, "parts strips untouched"
    assert len(ctx["hot"]) == 2, "input not mutated"
    # error safety
    bad = object()
    assert drop_across_strips(bad) is bad
    print("ok")


if __name__ == "__main__":
    run()
