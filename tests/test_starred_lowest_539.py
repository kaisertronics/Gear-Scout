from datetime import datetime, timedelta

from scrapers import starred_lowest as SL

NOW = datetime(2026, 12, 6, 12, 0, 0)


def kf(title):
    t = (title or "").lower()
    if "u87" in t:
        return "neumann:u87"
    if "414" in t:
        return "akg:414"
    return None


def day(n):
    return (NOW - timedelta(days=n)).isoformat()


CARD = {"global_id": "g1", "url": "http://x/1", "title": "Neumann U87 mic", "price": "$2,000"}


def run(rows, card=CARD):
    return SL.notes_from_rows([card], rows, now=NOW, key_fn=kf)


def row(price, title="Neumann U87 Ai", url="http://x/2", age=10):
    return {"url": url, "title": title, "price": price, "first_seen": day(age)}


def test_basic():
    assert run([row("$1,500"), row("$1,800", url="http://x/3")]) == {"g1": "lowest seen: $1,500"}


def test_not_lower():
    assert run([row("$2,000"), row("$2,500", url="http://x/3")]) == {}


def test_own_url_excluded():
    assert run([row("$1,500", url="http://x/1")]) == {}


def test_lots_and_pairs_excluded():
    assert run([row("$1,200", title="Neumann U87 lot of 3"), row("$1,200", title="Neumann U87 matched pair")]) == {}


def test_too_cheap_excluded():
    assert run([row("$300")]) == {}


def test_old_excluded():
    assert run([row("$1,500", age=200)]) == {}


def test_other_model_and_zero():
    assert run([row("$1,500", title="AKG 414"), row("0"), row(None, url="http://x/9")]) == {}


def test_card_without_price():
    assert run([row("$1,500")], dict(CARD, price=None)) == {}
