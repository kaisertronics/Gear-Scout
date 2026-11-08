from scrapers.trade_friendly import is_trade_friendly as t

YES = [
    "Neumann U87 will trade",
    "willing to trade for a 1073",
    "Open to trades",
    "open to trade",
    "Trade considered",
    "Trades considered!",
    "trades welcome",
    "I would trade for a preamp",
    "Interested in trades",
    "$900 or trade",
    "Trade for SM7B",
]
NO = [
    "No trades",
    "no trade",
    "Not trading",
    "No trade-ins please",
    "Great mic, cash only",
    "Price firm. Not open to trades.",
    "Won't trade",
    "Trade considered? sorry no trades",
    "",
]
for s in YES:
    assert t(s, None), s
    assert t("Mic", "Selling. " + s), s
for s in NO:
    assert not t(s, None), s
assert not t(None, None)
print("trade_friendly ok")
