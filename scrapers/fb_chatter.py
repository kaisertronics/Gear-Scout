"""Item 399: Facebook "chatter" filter learned from the owner's own hides.

Words and two-word phrases that show up in 3+ Facebook posts the owner HID, and in no
favorited / opened ad, and no more often in still-visible Facebook ads than in the hidden
ones, mark other Facebook posts as chatter ("looking for", "iso", "anyone know"...).
Show-time only: nothing is deleted or sent, starred / mic / Telex-named ads always stay.
The learned set is cached for 10 minutes. Any failure means nothing is dropped."""
import logging
import re
import sqlite3
import time

MIN_HIDDEN = 3
CACHE_SECONDS = 600
_FB = re.compile(r"^(?:FB |FB$|Facebook)", re.I)
_TOKEN = re.compile(r"[a-z][a-z']+")
_STOP = {"the", "and", "for", "with", "you", "your", "are", "has", "have", "this", "that", "from",
         "its", "it's", "but", "not", "new", "used", "just", "listed", "pair", "set", "free", "obo",
         "all", "any", "can", "one", "two", "out", "off", "per", "sale", "sell", "selling", "great",
         "good", "mint", "like", "very", "only", "other", "more", "than", "when", "what", "who"}
# Gear words are never learned as chatter on their own.
_GEAR = {"mic", "microphone", "preamp", "pre", "amp", "compressor", "eq", "equalizer", "interface",
         "monitor", "monitors", "speaker", "speakers", "studio", "audio", "tube", "ribbon", "condenser",
         "dynamic", "console", "mixer", "channel", "strip", "limiter", "outboard", "rack", "vintage",
         "analog", "digital", "cable", "cables", "headphones", "synth", "synthesizer", "guitar", "bass",
         "drum", "drums", "piano", "keyboard", "pedal", "effects", "reverb", "delay", "converter",
         "tape", "machine", "recorder", "monitor", "stand", "case", "capsule", "transformer"}

_cache = {"t": 0.0, "terms": frozenset()}


def is_facebook(l):
    return bool(_FB.match((l.get("source_name") or "")))


def _grams(title):
    """Lowercase one- and two-word phrases of a title (words only, no digits)."""
    words = _TOKEN.findall((title or "").lower().replace("’", "'"))
    out = set()
    for i, w in enumerate(words):
        if len(w) >= 3 and w not in _STOP and w not in _GEAR:
            out.add(w)
        if i + 1 < len(words):
            a, b = w, words[i + 1]
            if a not in _GEAR and b not in _GEAR:
                out.add(a + " " + b)
    return out


GEARISH_MIN = 3  # a word in this many non-Facebook (gear-site) titles is a brand/model/gear word


def learn(hidden_titles, kept_titles, visible_titles, min_hidden=MIN_HIDDEN, gear_titles=()):
    """Pure learning step. Returns the frozenset of chatter phrases. Any phrase with a word
    that is common in gear-site titles (brands, models, gear words) is ignored."""
    from collections import Counter
    gw = Counter()
    for t in gear_titles:
        gw.update(set(_TOKEN.findall((t or "").lower().replace("’", "'"))))
    gearish = {w for w, n in gw.items() if n >= GEARISH_MIN and w not in _STOP}
    hc, vc = Counter(), Counter()
    for t in hidden_titles:
        hc.update(_grams(t))
    for t in visible_titles:
        vc.update(_grams(t))
    kept = set()
    for t in kept_titles:
        kept |= _grams(t)
    out = set()
    for g, n in hc.items():
        if n < min_hidden or g in kept or vc.get(g, 0) > n:
            continue
        if " " in g and all(p in _STOP for p in g.split()):
            continue
        if any(p in gearish for p in g.split()):
            continue
        out.add(g)
    return frozenset(out)


def _load_terms():
    from scrapers import store
    p = "file:" + str(store.DB_PATH) + "?mode=ro"
    conn = sqlite3.connect(p, uri=True, timeout=5)
    try:
        conn.execute("PRAGMA busy_timeout = 5000")
        rows = conn.execute(
            "SELECT title, source_name, hidden, favorite, global_id FROM seen "
            "WHERE title IS NOT NULL AND (source_name LIKE 'FB%' OR source_name LIKE 'Facebook%')").fetchall()
        gear = [r[0] for r in conn.execute(
            "SELECT title FROM seen WHERE title IS NOT NULL AND source_name NOT LIKE 'FB%' "
            "AND source_name NOT LIKE 'Facebook%' ORDER BY rowid DESC LIMIT 40000")]
        opened = set()
        try:
            opened = {r[0] for r in conn.execute("SELECT global_id FROM ad_opens WHERE opens > 0")}
        except sqlite3.Error:
            pass
    finally:
        conn.close()
    hidden = [r[0] for r in rows if r[2]]
    kept = [r[0] for r in rows if r[3] or r[4] in opened]
    visible = [r[0] for r in rows if not r[2]]
    return learn(hidden, kept, visible, gear_titles=gear)


def learned_terms(force=False, now=None):
    """Cached (10 min) learned phrases; empty on any failure."""
    now = time.time() if now is None else now
    if not force and now - _cache["t"] < CACHE_SECONDS:
        return _cache["terms"]
    try:
        terms = _load_terms()
    except Exception:
        logging.exception("fb_chatter: couldn't learn from hides")
        terms = _cache["terms"]
    _cache["t"], _cache["terms"] = now, terms
    return terms


def is_chatter(title, terms):
    if not terms:
        return False
    g = _grams(title)
    return any(t in g for t in terms)


def drop_chatter(items, terms=None, telex_named=None):
    """Items without Facebook posts whose title carries learned chatter wording. Starred,
    mic-focus and Telex-named ads always stay; non-Facebook ads are never touched."""
    items = list(items or [])
    try:
        terms = learned_terms() if terms is None else terms
        if not terms:
            return items
        out = []
        for l in items:
            if (is_facebook(l) and not l.get("favorite") and not l.get("mic")
                    and not (telex_named and telex_named(l)) and is_chatter(l.get("title"), terms)):
                continue
            out.append(l)
        return out
    except Exception:
        logging.exception("fb_chatter: filter failed; keeping all")
        return items
