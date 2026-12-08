import time

import dashboard as D


def _render(sections):
    D._hunt_page_cache.clear()
    full = {k: [] for k in ("u87", "distressor", "la2a", "c1176", "eqp1a", "console", "api500", "sonyc",
                            "n1073", "wiring", "apollo", "ua610", "wardbeck", "audioscape")}
    full.update(sections)
    D._hunt_page_cache["hunt_page"] = (time.time(), {"sections": full, "value_table": {}, "empty_lines": {}})
    c = D.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/hunt", headers={"X-GearScout-Test": "1"})
    D._hunt_page_cache.clear()
    return r


def test_zero_ads():
    r = _render({})
    assert r.status_code == 200
    assert b"0 fresh ads across 0 lanes" in r.data
