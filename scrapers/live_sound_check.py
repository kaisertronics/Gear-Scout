"""Live-sound words self-check: look at the newest stored Home strip snapshot
(written by strip_watch.py) and list titles that mention live-sound gear
(PA, speaker cabs, subs, DJ...). Stored data only; sends nothing. Never raises."""
import json
import re

DEFAULT_PATH = "/data/strip_watch.json"
MAX_RESULTS = 20

_WORDS = re.compile(
    r"\b(?:pa\s+system|pa\s+speaker|speaker\s+cab(?:inet)?s?|stage\s+monitors?|"
    r"wedge\s+monitors?|sub\s*woofers?|dj|line\s+array|powered\s+speakers?)\b",
    re.IGNORECASE,
)


def leftovers(path=DEFAULT_PATH):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return []
        days = sorted(d for d in data if isinstance(data[d], dict))
        if not days:
            return []
        out = []
        for strip, s in data[days[-1]].items():
            titles = (s or {}).get("titles") or []
            for t in titles:
                t = str(t)
                if _WORDS.search(t):
                    out.append({"strip": strip, "title": t})
                    if len(out) >= MAX_RESULTS:
                        return out
        return out
    except Exception:
        return []
