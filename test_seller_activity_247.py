from datetime import datetime, timedelta, timezone

from scrapers import seller_activity as SA

now = datetime.now(timezone.utc)


def ago(d):
    return (now - timedelta(days=d)).isoformat()


# active: price changed 3 days ago
t = SA.line({}, [(ago(30), 1000), (ago(3), 900)])
assert t == "Active seller: price changed 3 days ago", t
# quiet: changed long ago, unchanged since
t = SA.line({}, [(ago(40), 1000), (ago(20), 900), (ago(5), 900)])
assert t == "Quiet seller: price unchanged for 20 days", t
# quiet: never changed, old first record
t = SA.line({}, [(ago(30), 500), (ago(1), 500)])
assert t == "Quiet seller: price unchanged for 30 days", t
# no history / unknown ages
assert SA.line({}, []) == ""
assert SA.line({}, None) == ""
assert SA.line({}, [("garbage", 500)]) == ""
# young history, no change -> nothing
assert SA.line({}, [(ago(5), 500), (ago(1), 500)]) == ""
# lines_for wraps errors and maps by id
out = SA.lines_for([{"global_id": "a"}, {"global_id": "b"}, None],
                   {"a": [(ago(30), 1), (ago(2), 2)], "b": []})
assert out == {"a": "Active seller: price changed 2 days ago"}, out
print("OK")
