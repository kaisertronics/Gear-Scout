"""Read-only: the title words that most often got ads dropped as "not audio" (saws, pumps,
cards...), for the weekly email. Stored data only: no network, nothing is written or hidden."""
import logging
import re
from datetime import datetime, timedelta, timezone

_STOP = {
    "audio", "pair", "used", "mint", "condition", "with", "and", "for", "the", "microphone", "microphones",
    "mic", "mics", "preamp", "compressor", "rack", "studio", "shure", "neumann", "this", "that", "from",
    "free", "shipping", "ship", "excellent", "great", "good", "like", "new", "works", "working", "sale",
    "very", "only", "other", "have", "your", "inch", "case", "power", "pro", "professional", "original",
    "vintage", "black", "white", "silver", "channel", "mixer", "console", "interface", "monitor", "speaker",
    "speakers", "tube", "analog", "digital", "equalizer", "unit", "box", "set", "kit", "lot", "open",
    "sennheiser", "akg", "rode", "neve", "api", "universal", "focusrite", "behringer", "yamaha",
}


def week_rows():
    """The last 7 days of stored ads, or [] on any problem."""
    try:
        from scrapers import wanted
        return list(wanted.recent_rows(days=7) or [])
    except Exception:
        logging.exception("junk words: couldn't load rows")
        return []


def top_words(rows, days=7, limit=8, now=None):
    """-> [(word, count, example_title)]: words in titles of dropped (non-audio) ads, seen in
    2+ different ads, most common first. Never raises."""
    try:
        from scrapers.non_audio_report import reason
        now = now or datetime.now(timezone.utc)
        cutoff = (now - timedelta(days=days)).isoformat()
        seen_ads = set()
        counts: dict = {}
        total: dict = {}
        examples: dict = {}
        for r in rows or []:
            try:
                if (r.get("first_seen") or "") < cutoff or r.get("favorite"):
                    continue
                title = r.get("title") or ""
                if not title:
                    continue
                key = (title.lower().strip(), r.get("price"))
                if key in seen_ads:
                    continue
                seen_ads.add(key)
                words = {w for w in re.findall(r"[a-z]+", title.lower()) if len(w) >= 3 and w not in _STOP}
                dropped = reason(r) in ("power tool", "not audio")
                for w in words:
                    total[w] = total.get(w, 0) + 1
                    if dropped:
                        counts[w] = counts.get(w, 0) + 1
                        examples.setdefault(w, title)
            except Exception:
                continue
        # a word only counts as junk when (nearly) every ad using it was dropped
        out = [(w, n, examples[w]) for w, n in counts.items() if n >= 2 and n / total[w] >= 0.8]
        out.sort(key=lambda t: (-t[1], t[0]))
        return out[:limit]
    except Exception:
        logging.exception("junk words failed")
        return []
