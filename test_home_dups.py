"""Home shows each ad once: same title+price on several sites/links folds into
one card, and strips skip ads an earlier section already showed."""
from scrapers.reposts import one_card_per_ad


def ad(url, title="API 312 500 Series Discrete Microphone Preamp", price="$679"):
    return {"url": url, "title": title, "price": price}


def main():
    # same dealer, four links (eBay x2, Reverb, own shop) -> one card, count 4
    four = [ad("https://ebay.com/a"), ad("https://ebay.com/b"), ad("https://reverb.com/c"), ad("https://vk.com/d")]
    out = one_card_per_ad(four)
    assert len(out) == 1 and out[0]["repost_count"] == 4, out
    assert "repost_count" not in four[0], "input dicts must not be changed"

    # same url twice -> one card, no repost badge
    out = one_card_per_ad([ad("https://x/1"), ad("https://x/1")])
    assert len(out) == 1 and not out[0].get("repost_count")

    # different price or title stay separate; short/no-price ads are kept
    mixed = [ad("u1"), ad("u2", price="$700"), ad("u3", title="Neve 1073 Preamp Module Pair"),
             {"url": "u4", "title": "x", "price": None}, {"url": "u5", "title": "x", "price": None}]
    assert len(one_card_per_ad(mixed)) == 5

    # cross-section: a strip skips what New already showed
    seen = set()
    new = one_card_per_ad([ad("n1")], seen)
    strip = one_card_per_ad([ad("s1"), ad("s2", title="Other Great Compressor Unit")], seen)
    assert len(new) == 1 and [l["url"] for l in strip] == ["s2"], strip
    print("test_home_dups: all passed")


if __name__ == "__main__":
    main()
