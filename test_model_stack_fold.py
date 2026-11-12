from scrapers.home_new_filter import fold_model_stacks

KEY = lambda t: "neumann:u87" if "u87" in (t or "").lower() else None
PRICE = lambda l: l.get("price")


def ad(n, price, day="2026-11-12", title="Neumann U87"):
    return {"url": "u%d" % n, "title": title, "price": price, "first_seen": day + "T10:00:00"}


def test_four_fold():
    items = [ad(1, 3000), ad(2, 1500), ad(3, 2000), ad(4, 1800), ad(5, 100, title="Shure SM58")]
    kept, stacks = fold_model_stacks(items, KEY, PRICE)
    assert [l["url"] for l in kept] == ["u2", "u4", "u5"]
    assert len(stacks) == 1 and [l["url"] for l in stacks[0]["items"]] == ["u1", "u3"]
    assert len(kept) + len(stacks[0]["items"]) == len(items)


def test_two_unchanged():
    items = [ad(1, 3000), ad(2, 1500)]
    kept, stacks = fold_model_stacks(items, KEY, PRICE)
    assert kept == items and stacks == []


def test_different_days_unchanged():
    items = [ad(1, 3000, "2026-11-12"), ad(2, 1500, "2026-11-11"), ad(3, 2000, "2026-11-10")]
    kept, stacks = fold_model_stacks(items, KEY, PRICE)
    assert kept == items and stacks == []


def test_unknown_model_unchanged():
    items = [ad(i, 100 * i, title="Mystery box") for i in range(1, 6)]
    kept, stacks = fold_model_stacks(items, KEY, PRICE)
    assert kept == items and stacks == []


if __name__ == "__main__":
    test_four_fold(); test_two_unchanged(); test_different_days_unchanged(); test_unknown_model_unchanged()
    print("ok")
