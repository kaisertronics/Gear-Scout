"""Item 431: the % under badge must agree with the sold comp shown on the card."""
from scrapers.badge_vs_comp import fix_card, fix_strip


def _card(price=307, sale="$328", deal=True, pct=24, comp_pct=24):
    return {"title": "Golden Age Pre-73 MKIV", "price": price,
            "sale": {"price": sale, "n": 4},
            "price_ctx": {"deal": deal, "pct_under": pct},
            "comp": {"label": "Used value", "ref": "$404", "pct": comp_pct}}


def test_disagreeing_badge_uses_visible_comp_and_drops_deal():
    c = _card()
    out = fix_card(c)
    assert out["price_ctx"]["pct_under"] == 6
    assert out["price_ctx"]["deal"] is False
    assert out["comp"]["pct"] == 6
    assert c["price_ctx"]["pct_under"] == 24  # original untouched


def test_mid_gap_keeps_deal_with_new_percent():
    out = fix_card(_card(price=250, sale="$328", pct=40, comp_pct=40))
    assert out["price_ctx"]["pct_under"] == 24
    assert out["price_ctx"]["deal"] is True


def test_close_enough_left_alone():
    c = _card(price=300, sale="$328", pct=12, comp_pct=12)
    assert fix_card(c) is c


def test_no_sold_comp_left_alone():
    c = _card()
    del c["sale"]
    assert fix_card(c) is c
    assert fix_strip([c]) == [c]


def test_dashboard_wires_home_new():
    src = open("dashboard.py").read()
    assert "new = _badge_vs_comp(new)" in src


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
