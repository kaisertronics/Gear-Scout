import dashboard


def test_bundle_gets_no_fair_range():
    f = dashboard.app.jinja_env.filters["fair_range"]
    assert f({"title": "Solid State Logic SSL 18 + Alpha 8 Bundle - MINT"}) is None
    assert f({"title": "AKG C414 XLS Vocal Recording Bundle"}) is None


def test_non_dict_gets_none():
    assert dashboard.app.jinja_env.filters["fair_range"](None) is None


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
