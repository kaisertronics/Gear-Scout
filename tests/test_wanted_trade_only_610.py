"""Wanted-ad sniper skips trade-only ads (Dec 12)."""
from scrapers import wanted_ads as W


def _row(title, desc=""):
    return {"url": title, "title": title, "price": "$1", "description": desc,
            "source_name": "Facebook Marketplace"}


def test_trade_only_skipped(monkeypatch=None):
    import scrapers.finder_rows as FR
    FR.is_local = lambda s: True
    rows = [_row("Manley VOX BOX (Trade Only) compressor preamp"),
            _row("Manley VOX BOX compressor preamp", "no cash, swap only"),
            _row("Manley VOX BOX compressor preamp")]
    out = W.pick(rows, lambda t: 2000)
    assert len(out) == 1, out
    assert "Trade" not in out[0]["title"]


if __name__ == "__main__":
    test_trade_only_skipped()
    print("ok")
