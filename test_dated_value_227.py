"""Standalone test: python test_dated_value_227.py"""
import time
from datetime import datetime, timedelta, timezone

from scrapers import market_value

saved = {k: market_value._cache.get(k) for k in ("at", "idx", "sold", "sold_newest")}
orig_support = market_value.value_support


def iso(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


try:
    c = market_value._cache
    c["at"] = time.time()
    c["idx"] = {"old": (1000, 5), "new": (1000, 5), "few": (1000, 5), "bad": (1000, 5), "none": (1000, 5)}
    c["sold"] = {"old": (900, 4), "new": (900, 4), "few": (900, 2), "bad": (900, 4), "none": (900, 4)}
    c["sold_newest"] = {"old": iso(120), "new": iso(10), "few": iso(200), "bad": "not a date",
                        "naive": "2020-01-01T00:00:00"}
    assert market_value.DATED_DAYS == 90
    assert market_value.support_for_key("old")["dated"] is True
    assert market_value.support_for_key("new")["dated"] is False
    assert market_value.support_for_key("few")["dated"] is False   # under MIN_N sold prices
    assert market_value.support_for_key("bad")["dated"] is False   # unparseable
    assert market_value.support_for_key("none")["dated"] is False  # no newest date
    assert market_value.support_for_key(None)["sold_n"] == 0
    s = market_value.support_for_key("old")
    assert {"n", "sold_n", "thin"} <= set(s)

    # render check
    import dashboard
    from flask import render_template_string
    tpl = "{% if l|dated_value %}value may be dated{% else %}fresh{% endif %}"
    market_value.value_support = lambda t: market_value.support_for_key(t)
    with dashboard.app.test_request_context("/"):
        mk = lambda t, label="Used market": {"title": t, "comp": {"label": label}}
        assert render_template_string(tpl, l=mk("old")) == "value may be dated"
        assert render_template_string(tpl, l=mk("new")) == "fresh"
        assert render_template_string(tpl, l=mk("old", "Sold")) == "fresh"
        assert render_template_string(tpl, l=None) == "fresh"
finally:
    market_value.value_support = orig_support
    market_value._cache.update(saved)
print("ok")
