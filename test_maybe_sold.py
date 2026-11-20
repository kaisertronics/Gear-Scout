from datetime import datetime, timedelta, timezone

from scrapers.maybe_sold import is_maybe_sold, maybe_sold

now = datetime.now(timezone.utc)
newest = {"FB Marketplace": now}


def card(**kw):
    d = {"source_name": "FB Marketplace", "last_seen": (now - timedelta(hours=10)).isoformat()}
    d.update(kw)
    return d


assert is_maybe_sold(card(), newest) is True, "old card should be tagged"
assert is_maybe_sold(card(last_seen=(now - timedelta(hours=2)).isoformat()), newest) is False, "fresh"
assert is_maybe_sold(card(favorite=1), newest) is False, "favorite"
assert is_maybe_sold(card(last_seen=None), newest) is False, "missing last_seen"
assert is_maybe_sold(card(pending=1), newest) is False, "pending"
assert is_maybe_sold(card(sold=1), newest) is False, "sold"
assert is_maybe_sold(card(source_name="Other"), newest) is False, "untrusted source"
assert is_maybe_sold(card(last_seen="garbage"), newest) is False, "bad date"
assert maybe_sold({}) is False
print("test_maybe_sold OK")
