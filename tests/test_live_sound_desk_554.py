from scrapers import desk_shelf as DS

TITLES = ["Midas M32R digital console", "DiGiCo SD11 church install", "Soundcraft Vi1 FOH",
          "SSL 4000 G console", "Neve 5316", "Trident 80B"]


def row(title, i):
    return {"title": title, "url": "http://x/%d" % i, "price": 5000,
            "posted_at": "2026-12-0%dT12:00:00+00:00" % (7 - i)}


def test_is_live_sound_desk():
    assert [DS.is_live_sound_desk(t) for t in TITLES] == [True, True, True, False, False, False]
    assert DS.is_live_sound_desk("stage box") and not DS.is_live_sound_desk("Delivered SSL")
    assert not DS.is_live_sound_desk(None)


def test_pick_sorts_live_below_studio_and_hides_nothing():
    rows = [row(t, i) for i, t in enumerate(TITLES)]
    out = DS.pick(rows, cap=20)
    titles = [r["title"] for r in out]
    assert "SSL 4000 G console" in titles and any(r["desk_live"] for r in out)
    assert titles.index("SSL 4000 G console") < min(i for i, r in enumerate(out) if r["desk_live"])
    flags = [r["desk_live"] for r in out]
    assert flags == sorted(flags)  # all studio first, live-sound last
    live = [r["title"] for r in out if r["desk_live"]]
    assert live == [t for t in TITLES[:3] if t in live]  # order kept within the group


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
