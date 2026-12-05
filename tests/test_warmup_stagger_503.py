import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dashboard as d


def test_stagger_runs_one_at_a_time_in_order():
    log = []
    live = []

    def mk(n, boom=False):
        def step():
            live.append(n)
            assert len(live) == 1  # never two at once
            log.append(n)
            time.sleep(0.02)
            live.remove(n)
            if boom:
                raise RuntimeError("x")
        return step

    t = d._startup_stagger([mk(1), mk(2, True), mk(3)], gap=0.01, wait=0)
    t.join(5)
    assert log == [1, 2, 3]  # a failing step doesn't stop the rest


def test_stagger_waits_for_home_and_mics():
    ev = d._page_warm
    old = {k: ev[k].is_set() for k in ("home", "mics")}
    for k in old:
        ev[k].clear()
    try:
        ran = []
        t = d._startup_stagger([lambda: ran.append(1)], gap=0.0, wait=time.time() - d._started_at + 1.0)
        time.sleep(0.3)
        assert ran == []  # held back while Home / Mics are not built yet
        ev["home"].set()
        ev["mics"].set()
        t.join(5)
        assert ran == [1]
    finally:
        for k, v in old.items():
            ev[k].set() if v else ev[k].clear()


def test_saved_copy_age_limits(tmp_path=None):
    import tempfile
    from pathlib import Path
    tmp = Path(tempfile.mkdtemp())
    f = tmp / "x_snapshot.html"
    f.write_text('<section class="panel">hi</section>')
    old_file = d._page_file
    old_gone = d._page_has_gone_ads
    d._page_file = lambda name: f
    d._page_has_gone_ads = lambda html: False
    try:
        two_h = time.time() - 2 * 3600
        os.utime(f, (two_h, two_h))
        assert d._page_saved("x") is None  # normal limit: 20 minutes
        got = d._page_saved("x", d.PAGE_STANDIN_MAX_AGE)  # start-up stand-in: 3 hours
        assert got and "Updating" in got
        four_h = time.time() - 4 * 3600
        os.utime(f, (four_h, four_h))
        assert d._page_saved("x", d.PAGE_STANDIN_MAX_AGE) is None
    finally:
        d._page_file = old_file
        d._page_has_gone_ads = old_gone


if __name__ == "__main__":
    test_stagger_runs_one_at_a_time_in_order()
    test_stagger_waits_for_home_and_mics()
    test_saved_copy_age_limits()
    print("ok")
