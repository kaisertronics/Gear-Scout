"""Plain script: python3 tests/test_new_24h_538.py"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dashboard import _new_24h_count

now = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
def ago(h):
    return (now - timedelta(hours=h)).isoformat()

assert _new_24h_count(None, now) == 0
assert _new_24h_count([], now) == 0
bands = [
    {"items": [{"posted_at": ago(1)}, {"posted_at": ago(23)}, {"posted_at": ago(25)},
               {"first_seen": ago(2)}, {"title": "no time"}, {"posted_at": "garbage"}]},
    {"items": [{"posted_at": ago(-5)}, "not a dict", {"posted_at": None, "first_seen": None}]},
    "bad band",
]
assert _new_24h_count(bands, now) == 3, _new_24h_count(bands, now)
print("ok")
