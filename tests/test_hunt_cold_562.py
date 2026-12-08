import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dashboard as D  # noqa: E402
from scrapers import hunt_board as HB  # noqa: E402


def nojunk(r):
    return False


def row(title, price, n=0):
    return {"title": title, "price": price, "url": "http://x/%s%s%d" % (title.replace(" ", ""), price, n)}


ROWS = [row("Neumann U87 Ai", "$1,500"), row("Neumann U87", "$900"), row("Neumann U87 DROP", "$800"),
        row("Empirical Labs Distressor", "$1,100"), row("Distressor pair", "$2,000"),
        row("Teletronix LA-2A", "$2,500"), row("Universal Audio 610-B preamp", "$1,400"),
        row("Universal Audio 2-610", "$1,100"), row("Neve 1073 preamp", "$1,800"),
        row("UA Apollo Twin X", "$700"), row("Shure SM57", "$90")]


def fake_decorate(listings):
    """Stands in for _decorate: per-card field, drops some ads (like the exclude words do)."""
    out = []
    for l in listings:
        if "DROP" in (l.get("title") or ""):
            continue
        l["decorated"] = True
        out.append(l)
    return out


def old_way(picked, sections):
    """The pre-562 page code: one decorate call per lane."""
    out = {k: [] for k in sections}
    for k, lst in picked.items():
        by_url = {r["url"]: r for r in lst}
        for l in fake_decorate(list(by_url.values())):
            l["hunt"] = (by_url.get(l.get("url")) or {}).get("hunt")
            out[k].append(l)
        out[k].sort(key=lambda l: ((l.get("hunt") or {}).get("price") or 0, str(l.get("url"))))
    return out


def test_one_pass_equals_per_lane():
    sections = {k: [] for k in HB.select([], junk_fn=nojunk)}
    old = old_way(HB.select([dict(r) for r in ROWS], junk_fn=nojunk), sections)
    calls = []

    def counting(listings):
        calls.append(len(listings))
        return fake_decorate(listings)
    new = D._hunt_sections(HB.select([dict(r) for r in ROWS], junk_fn=nojunk), sections, decorate=counting)
    assert len(calls) == 1, calls
    assert list(new) == list(old)
    for k in old:
        assert [(l["url"], l["hunt"]) for l in new[k]] == [(l["url"], l["hunt"]) for l in old[k]], k
        assert all(l.get("decorated") for l in new[k])
    assert [l["hunt"]["price"] for l in new["u87"]] == [900, 1500]
    assert [l["hunt"]["price"] for l in new["ua610"]] == [1100, 1400]
    assert sum(len(v) for v in new.values()) == 9  # the DROP ad is gone, the SM57 never counted


def test_empty():
    sections = {k: [] for k in HB.select([], junk_fn=nojunk)}
    out = D._hunt_sections(HB.select([], junk_fn=nojunk), sections, decorate=fake_decorate)
    assert out == sections


def test_hunt_page_200():
    c = D.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/hunt", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
