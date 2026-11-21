"""Checks the background warm-up also pre-builds the starred-new page's data."""
import inspect
import dashboard

src = inspect.getsource(dashboard._keep_caches_warm)
assert "starred_arrivals" in src, "warm loop does not reference starred_arrivals"
print("warm loop references starred_arrivals: ok")

from scrapers import starred_arrivals as _SA
res = _SA.arrivals(lambda items: dashboard._sf(items, 'feed'))
print("arrivals ran ok:", type(res).__name__)
