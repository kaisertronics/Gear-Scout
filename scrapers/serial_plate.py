"""Serial plate reader. For STARRED vintage / boutique outboard ads only: asks
the owner's free Gemini key to read a serial number off the ad's photo, then
runs it through serial_check. Each ad is read at most once (cached in the
serial_reads table), at most MAX_PER_HOUR new reads per hour, and it stops when
Gemini says it's busy (scrapers/gemini_pause.py), so other Gemini features keep
their share of the free quota. Runs in the background (main.py); pages only read the cache. Shows nothing when the model
is unsure, no serial is visible, or anything fails."""
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

logger = logging.getLogger(__name__)

MAX_PER_HOUR = 3

PLATE_PROMPT = """You're looking at a photo from a used pro-audio listing.
Listing title: {title}
If a serial number plate or stamped serial number is clearly readable in the photo, read it.
Answer in JSON: {{"serial": "<digits only, or empty string>", "confidence": "high" | "medium" | "low"}}
Only give a serial when you can read every digit clearly. If unsure or none is visible, use "" and "low"."""

_GEAR = re.compile(
    r"vintage|boutique|neve|api\b|pultec|1176|la-?2a|la-?3a|fairchild|telefunken|u[\s-]?47|u[\s-]?67|u[\s-]?87|"
    r"neumann|ampex|emt|helios|rca|siemens|eventide|urei|universal audio|teletronix|distressor|manley|"
    r"culture vulture|chandler|emi|trident|calrec|langevin|altec|collins|gates|sta-?level|tube|valve",
    re.I)
_OUTBOARD = re.compile(r"outboard|preamp|compressor|limiter|equalizer|\beq\b|channel strip|pre-?amp|mic|microphone|rack", re.I)


def _ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS serial_reads (url TEXT PRIMARY KEY, serial TEXT, at TEXT)")


def eligible(r: dict) -> bool:
    try:
        if not r.get("favorite") or r.get("sold") or not r.get("image_url") or not r.get("url"):
            return False
        text = f"{r.get('title') or ''} {r.get('category') or ''}"
        return bool(_GEAR.search(text)) and bool(_OUTBOARD.search(text) or _GEAR.search(r.get("title") or ""))
    except Exception:
        return False


def _label(title: Optional[str], serial: str) -> Optional[str]:
    from scrapers.serial_check import check
    lab = check(f"{title or ''} serial {serial}", None)
    return f"{lab} (read from photo)" if lab else None


def notes(rows: list[dict]) -> dict:
    """{url: label} from the cache only. Never calls the AI; never raises."""
    try:
        from scrapers.store import _conn
        by_url = {r["url"]: r for r in rows if r.get("url") and r.get("favorite")}
        if not by_url:
            return {}
        urls = list(by_url)
        out = {}
        with _conn() as conn:
            _ensure(conn)
            for i in range(0, len(urls), 500):
                chunk = urls[i:i + 500]
                for u, s in conn.execute(
                        f"SELECT url, serial FROM serial_reads WHERE url IN ({','.join('?' * len(chunk))}) AND serial != ''",
                        chunk):
                    lab = _label(by_url[u].get("title"), s)
                    if lab:
                        out[u] = lab
        return out
    except Exception:
        return {}


def _record(url: str, serial: str) -> None:
    from scrapers.store import _conn
    with _conn() as conn:
        _ensure(conn)
        conn.execute("INSERT OR REPLACE INTO serial_reads VALUES (?, ?, ?)",
                     (url, serial, datetime.now(timezone.utc).isoformat()))
        conn.commit()


def run(cfg: dict, limit: int = MAX_PER_HOUR) -> int:
    """Reads new starred ads (background). Returns how many were read."""
    try:
        key = ((cfg.get("ai") or {}).get("gemini_api_key") or "").strip()
        from scrapers import gemini_pause
        if not key or gemini_pause.paused() or not gemini_pause.allowed(__name__):
            return 0
        from scrapers.assistant import _generate, _photo
        from scrapers.store import _conn, favorite_listings
        since = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        with _conn() as conn:
            _ensure(conn)
            recent = conn.execute("SELECT COUNT(*) FROM serial_reads WHERE at > ?", (since,)).fetchone()[0]
            done = {u for (u,) in conn.execute("SELECT url FROM serial_reads")}
        budget = min(limit, MAX_PER_HOUR - recent)
        n = 0
        for r in favorite_listings(limit=300):
            if n >= budget or not gemini_pause.allowed(__name__):
                break
            if r["url"] in done or not eligible(r):
                continue
            photo = _photo(r.get("image_url"))
            if not photo:
                _record(r["url"], "")  # no usable photo: don't fetch it again
                n += 1
                continue
            try:
                out = json.loads(_generate(key, PLATE_PROMPT.format(title=r.get("title") or ""),
                                           json_mode=True, images=[photo]))
            except Exception as e:
                logger.info("Serial plate read failed: %s", e)
                if gemini_pause.busy(e):
                    gemini_pause.pause()
                    break
                _record(r["url"], "")  # this photo is the problem: don't try it again
                n += 1
                continue
            serial = ""
            if isinstance(out, dict) and str(out.get("confidence") or "").lower() == "high":
                serial = re.sub(r"\D", "", str(out.get("serial") or ""))
                if not 3 <= len(serial) <= 7:
                    serial = ""
            _record(r["url"], serial)
            n += 1
        return n
    except Exception:
        logger.info("Serial plate run skipped", exc_info=True)
        return 0
