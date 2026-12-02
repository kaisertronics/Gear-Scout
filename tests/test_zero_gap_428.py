"""Item 428: zero-gap drop also covers the preamp and monitor strips."""
from scrapers.zero_gap import filter_strip


def _card(price, comp, n=4, fav=False):
    return {"title": "x", "price": price, "favorite": fav, "sale": {"price": comp, "n": n}}


def test_drops_zero_gap_keeps_real_deals():
    cards = [_card(699, 700), _card(500, 700), _card(699, 700, fav=True), _card(699, 700, n=2)]
    out = filter_strip(cards)
    assert [c["price"] for c in out] == [500, 699, 699]
    assert out[1]["favorite"] is True


def test_dashboard_wires_strips():
    src = open("dashboard.py").read()
    assert "preamp_lane = _zero_gap(preamp_lane)" in src
    assert "monitor_strip = _zero_gap(monitor_strip)" in src
