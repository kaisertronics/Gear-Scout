"""Standalone test: python test_value_basis_229.py"""
from scrapers import market_value

orig_support = market_value.value_support

try:
    import dashboard
    from flask import render_template_string

    tpl = "{{ l|value_basis_note }}"
    mk = lambda t="x", label="Used market": {"title": t, "comp": {"label": label}}

    def boom(t):
        raise RuntimeError("x")

    with dashboard.app.test_request_context("/"):
        market_value.value_support = lambda t: {"n": 6, "sold_n": 4}
        assert render_template_string(tpl, l=mk()) == "Based on 4 sold prices"
        market_value.value_support = lambda t: {"n": 6, "sold_n": 1}
        assert render_template_string(tpl, l=mk()) == "Based on 1 sold price"
        market_value.value_support = lambda t: {"n": 5, "sold_n": 0}
        assert render_template_string(tpl, l=mk()) == "Based on 5 asking prices"
        market_value.value_support = lambda t: {"n": 0, "sold_n": 0}
        assert render_template_string(tpl, l=mk()) == ""
        market_value.value_support = lambda t: {}
        assert render_template_string(tpl, l=mk()) == ""
        market_value.value_support = boom
        assert render_template_string(tpl, l=mk()) == ""
        market_value.value_support = lambda t: {"n": 6, "sold_n": 4}
        assert render_template_string(tpl, l=mk(label="Sold")) == ""
        assert render_template_string(tpl, l=None) == ""
        assert render_template_string(tpl, l={"title": "x"}) == ""
finally:
    market_value.value_support = orig_support
print("ok")
