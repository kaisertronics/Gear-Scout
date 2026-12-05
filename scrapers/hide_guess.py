"""
Guess why an ad was hidden, from its title alone (display only, read-only).

Used by the Health page to show a rough picture of the ads you hid before the
"why did you hide it" question existed. Changes no filters or settings.
"""
import re

from scrapers import accessory_terms

LIMIT = 5000

_GUITAR = re.compile(
    r"\b(guitars?|strat|stratocaster|telecaster|les\s*paul|sg|bass\s*guitar|ukulele|"
    r"banjo|mandolin|acoustic\s*guitar|electric\s*guitar|humbucker|fretboard|"
    r"guitar\s*pedal|pedalboard|guitar\s*amp|combo\s*amp|amp\s*head)\b", re.I)

_NOT_STUDIO = re.compile(
    r"\b(drum\s*kit|drum\s*set|snare|cymbals?|piano|keyboard\s*stand|trombone|trumpet|"
    r"saxophone|violin|flute|clarinet|dj\s*controller|turntable|karaoke|speaker\s*stand|"
    r"car\s*(audio|stereo)|subwoofer|soundbar|home\s*theat(er|re)|receiver|vinyl|"
    r"records?|cd\s*player|cassette|boombox|headphone\s*amp\s*lot|tv|television|"
    r"phone|iphone|laptop|printer|vacuum|drill|saw|wrench|toolbox)\b", re.I)

_PRICE = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d{4,})")


def guess_reason(title):
    """One of 'not studio gear', 'guitar', 'accessory', 'too pricey', or None."""
    t = str(title or "").strip()
    if not t:
        return None
    if _GUITAR.search(t):
        return "guitar"
    if _NOT_STUDIO.search(t):
        return "not studio gear"
    if accessory_terms._ACCESSORY.search(t):
        return "accessory"
    m = _PRICE.search(t)
    if m:
        try:
            if int(m.group(1).replace(",", "")) > 3000:
                return "too pricey"
        except ValueError:
            pass
    return None


def top_guesses(n=5):
    """[(label, count)] for the most recent hidden ads that have no recorded reason."""
    from scrapers.store import _conn
    conn = _conn()
    try:
        try:
            have = {r[0] for r in conn.execute("SELECT title FROM hide_reasons") if r[0]}
        except Exception:
            have = set()
        rows = conn.execute(
            "SELECT title FROM hidden_keys ORDER BY created DESC LIMIT ?", (LIMIT,)
        ).fetchall()
    finally:
        try:
            conn.close()
        except Exception:
            pass
    counts = {}
    for (title,) in rows:
        if not title or title in have:
            continue
        g = guess_reason(title)
        if g:
            counts[g] = counts.get(g, 0) + 1
    return sorted(counts.items(), key=lambda kv: -kv[1])[:n]
