"""Unit tests for scrapers.home_new_filter.fold_across_strips (Home cross-strip model fold)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.home_new_filter import fold_across_strips, fold_title
from scrapers.enrich import model_key

MODELS = ["Avantone CLA-10", "Phonic T8100", "Hairball Audio Lola 500 Series Mic Preamp"]
# Focal Spirit Pro has no model key today (model_key returns None), so it is never folded.
FOCAL = "Focal Spirit Pro Closed Back Headphones"


def ad(title, n, **kw):
    d = {"title": title, "url": "http://x/%s" % n, "price": "$500", "first_seen": "2026-11-17"}
    d.update(kw)
    return d


def main():
    for m in MODELS:
        assert model_key(fold_title(m)), "model_key empty for " + m
    new = [ad(m + " monitors", "n%d" % i) for i, m in enumerate(MODELS)]
    hot = [ad(m + " pair", "h%d" % i) for i, m in enumerate(MODELS)]
    hot.append(ad("Neve 1073 preamp unique", "hu"))
    new.append(ad(FOCAL, "nf"))
    hot.append(ad(FOCAL, "hf"))
    local = [ad("Avantone CLA-10 local pickup", "l0"), ad("Totally Unique Widget 9000", "lu")]
    res = fold_across_strips([(new, []), (hot, []), (local, [])], model_key)
    (nk, ns), (hk, hs), (lk, ls) = res
    assert len(nk) == 4 and [l["url"] for l in nk] == [l["url"] for l in new]
    hk_titles = [l["title"] for l in hk]
    assert hk_titles == ["Neve 1073 preamp unique", FOCAL], hk_titles  # unique + unkeyed untouched
    assert [l["title"] for l in lk] == ["Totally Unique Widget 9000"], lk
    assert len(ns) == 3 and not hs and not ls
    by = {s["model"]: s for s in ns}
    avan = by[model_key(fold_title("Avantone CLA-10 monitors"))]
    assert len(avan["items"]) == 2  # one from hot, one from local
    for m in MODELS[1:]:
        assert len(by[model_key(fold_title(m))]["items"]) == 1
    total = len(nk) + len(hk) + len(lk) + sum(len(s["items"]) for s in ns)
    assert total == len(new) + len(hot) + len(local), "nothing may be deleted"
    assert len(avan["items"]) == 2

    # existing stack gets appended to, rows_key honoured
    k = model_key(fold_title("Phonic T8100"))
    ex = [{"model": k, "rows": [ad("Phonic T8100 c", "e1")], "label": "Phonic T8100"}]
    r = fold_across_strips([([ad("Phonic T8100 a", "a")], ex), ([ad("Phonic T8100 b", "b")], [])],
                           model_key, rows_key="rows")
    assert len(r[0][1]) == 1 and len(r[0][1][0]["rows"]) == 2 and r[1][0] == []

    # mic / favorite ads are never folded
    r = fold_across_strips([([ad("Phonic T8100 a", "a")], []),
                            ([ad("Phonic T8100 b", "b", favorite=True), ad("Phonic T8100 c", "c", mic=True)], [])],
                           model_key)
    assert len(r[1][0]) == 2 and not r[0][1]

    # repeats inside one strip are left to the per-strip fold
    r = fold_across_strips([([ad("Phonic T8100 a", "a"), ad("Phonic T8100 b", "b")], [])], model_key)
    assert len(r[0][0]) == 2
    print("test_cross_strip_fold: all OK")


if __name__ == "__main__":
    main()
