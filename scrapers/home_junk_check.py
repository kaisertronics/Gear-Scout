"""Read-only report for /health: recent ads that would show on Home (they pass the studio-gear
check) but whose title has a word that never belongs on studio gear (card lot, jersey, funko...).
Stored data only: no network, nothing is written, nothing is hidden or changed."""
import logging
import re
import threading
import time
from datetime import datetime, timedelta, timezone

JUNK_WORDS = ("card lot", "trading card", "jersey", "toy", "toys", "guitar pedal case", "funko",
              "baseball", "basketball", "football", "action figure", "nfl", "nba", "mlb", "lego",
              "pokemon", "hot wheels", "barbie", "comic book",
              # power tools, shop machines, pumps (no plain "pump", "router" or "drill": audio uses them)
              "table saw", "band saw", "miter saw", "mitre saw", "circular saw", "chop saw",
              "scroll saw", "radial arm saw", "drill press", "jointer", "planer", "wood lathe",
              "lathe", "air compressor", "sump pump", "pressure washer", "chainsaw", "welder",
              "sports card", "sports cards", "rookie card",
              # PA / live-sound / DJ gear that isn't studio gear (no plain "powered" or "speaker": studio monitors use them)
              "karaoke", "pa speaker", "pa speakers", "pa system", "dj controller", "dj mixer",
              "dj speaker", "dj speakers", "line array", "party speaker", "djing")
_RX = {w: re.compile(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", re.I) for w in JUNK_WORDS}

_CACHE_SECS = 900
_cache: dict = {"at": 0.0, "data": []}
_lock = threading.Lock()


def find(titles_or_rows, limit=15, examples=2):
    """titles_or_rows: titles (str) or listing dicts with a "title". Returns
    [{"word","count","examples":[titles up to 2]}], most ads first. Never raises on a bad item."""
    groups: dict = {}
    seen = set()
    for item in titles_or_rows or []:
        try:
            t = item.get("title") if isinstance(item, dict) else item
            if not isinstance(t, str) or not t.strip():
                continue
            key = t.lower().strip()
            if key in seen:
                continue
            seen.add(key)
            for w, rx in _RX.items():
                if rx.search(t):
                    g = groups.setdefault(w, {"word": w, "count": 0, "examples": []})
                    g["count"] += 1
                    if len(g["examples"]) < examples:
                        g["examples"].append(t.strip())
        except Exception:
            continue
    out = sorted(groups.values(), key=lambda g: (-g["count"], g["word"]))
    return out[:limit]


def report(cfg=None, hours=48):
    """Cached 15 minutes. Uses recent first-seen ads that pass the studio-gear check (what Home
    would show). [] on any error."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        from scrapers import wanted
        from scrapers import non_audio_report
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        rows = [r for r in wanted.recent_rows(days=3)
                if (r.get("first_seen") or "") >= cutoff and not non_audio_report.reason(r)]
        data = find(rows)
    except Exception:
        logging.exception("Couldn't build the Home junk check")
        return []
    with _lock:
        _cache.update(at=time.time(), data=data)
    return data
