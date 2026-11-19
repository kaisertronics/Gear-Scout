import logging
import sys
import types

try:
    import requests  # noqa: F401
except ImportError:  # host python may lack it; the test never makes HTTP calls
    sys.modules["requests"] = types.ModuleType("requests")

from scrapers import reverb_api


class Grab(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


h = Grab()
reverb_api.logger.addHandler(h)
reverb_api.logger.setLevel(logging.INFO)

batch = [{"id": 1, "title": "x", "stats": {"views": 10, "watches": 3}}]

reverb_api._last_stats_log_date = None
reverb_api._log_stats_sample([])
assert h.lines == [], "empty batch must not log"

reverb_api._log_stats_sample(batch)
reverb_api._log_stats_sample(batch)
assert len(h.lines) == 1, h.lines
assert "keys=['views', 'watches']" in h.lines[0], h.lines[0]
assert "Reverb stats sample" in h.lines[0]

# missing stats: new day, must not crash
reverb_api._last_stats_log_date = None
reverb_api._log_stats_sample([{"id": 2}])
assert len(h.lines) == 2 and "keys=none" in h.lines[1], h.lines

# junk input never raises
reverb_api._last_stats_log_date = None
reverb_api._log_stats_sample(["notadict"])
reverb_api._log_stats_sample(None)
print("ok")
