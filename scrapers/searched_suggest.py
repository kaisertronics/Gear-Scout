"""Suggest Telex List terms from model-like things the owner searched 2+ times.

Reads search_history for the last 60 days. Never raises: returns [] on any error.
"""
import logging
import re
from datetime import datetime, timedelta, timezone

from scrapers.store import _conn

log = logging.getLogger(__name__)

DAYS = 60
MIN_TIMES = 2


def _model_like(q: str) -> bool:
    if not (3 <= len(q) <= 40):
        return False
    if not re.search(r"\d", q) or not re.search(r"[a-z]", q):
        return False
    # only a price / number such as "$500", "1,200 usd", "500 dollars"
    if re.fullmatch(r"[\$\d.,\s]*(usd|dollars?|bucks|k)?", q):
        return False
    return True


def _covered(q: str, term_list: list) -> bool:
    words = re.findall(r"[a-z0-9]+", q)
    for t in term_list:
        if q in t or t in q:
            return True
        if words and all(w in t for w in words):
            return True
    return False


def suggest(terms, limit=6):
    try:
        if isinstance(terms, str):
            terms = [terms]
        term_list = []
        for t in terms or []:
            for part in str(t).split(","):
                part = part.strip().lower()
                if part:
                    term_list.append(part)
        cutoff = (datetime.now(timezone.utc) - timedelta(days=DAYS)).isoformat()
        counts = {}
        with _conn() as conn:
            for q, n in conn.execute(
                    "SELECT LOWER(TRIM(query)), COUNT(*) FROM search_history "
                    "WHERE searched_at >= ? GROUP BY LOWER(TRIM(query))", (cutoff,)):
                if q and n >= MIN_TIMES and _model_like(q):
                    counts[q] = n
        out = [{"term": q, "count": n} for q, n in counts.items() if not _covered(q, term_list)]
        out.sort(key=lambda d: (-d["count"], d["term"]))
        return out[:limit]
    except Exception:
        log.exception("searched_suggest failed")
        return []
