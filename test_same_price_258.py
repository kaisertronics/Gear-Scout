from datetime import datetime, timedelta, timezone

from scrapers.same_price import label, TEXT

now = datetime.now(timezone.utc)
old = (now - timedelta(days=20)).isoformat()
new = (now - timedelta(days=3)).isoformat()

# tagged: old ad, flat price history
assert label([("a", 900), ("b", 900)], old) == TEXT
assert label([], old) == TEXT
# untagged: too new
assert label([("a", 900)], new) == ""
# untagged: price moved
assert label([("a", 1000), ("b", 900)], old) == ""
# untagged: unknown first_seen
assert label([("a", 900)], None) == ""
assert label([("a", 900)], "garbage") == ""
print("same_price tests passed")
