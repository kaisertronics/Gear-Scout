"""Tests for scrapers/repeat_lister.py: same seller, 3+ ads of one model."""
import time

from scrapers import repeat_lister as rl
from scrapers.enrich import model_key

T = "Neumann U87 Ai microphone"


def load(rows):
    """Fill the cache from (title, url, seller) rows, as _build would."""
    idx = rl._group(rows, model_key)
    rl._cache.update(at=time.time(), index=idx)


def note(title, seller):
    return rl.repeat_note({"title": title, "seller": seller})


assert model_key(T), "test title needs a model key"

# 3 ads, same seller, same model -> note (seller match is case-insensitive)
load([(T, "u1", "Bob"), (T + " mint", "u2", "bob"), (T + " case", "u3", " BOB ")])
r = note(T, "Bob")
assert r == {"n": 3, "text": "Same seller, 3 ads of this model"}, r

# same url listed twice counts once -> only 2 ads
load([(T, "u1", "bob"), (T, "u1", "bob"), (T, "u2", "bob")])
assert note(T, "bob") is None

# 2 ads -> None
load([(T, "u1", "bob"), (T, "u2", "bob")])
assert note(T, "bob") is None

# 3 ads but spread over different sellers -> None
load([(T, "u1", "bob"), (T, "u2", "amy"), (T, "u3", "cal")])
assert note(T, "bob") is None

# no seller -> None, even if rows with empty sellers pile up
load([(T, "u1", ""), (T, "u2", None), (T, "u3", "  ")])
assert note(T, "") is None and note(T, None) is None

# no model key / not a dict -> None
load([(T, "u1", "bob"), (T, "u2", "bob"), (T, "u3", "bob")])
assert note("vintage thing", "bob") is None
assert note(None, "bob") is None
assert rl.repeat_note(None) is None

print("repeat_lister tests passed")
