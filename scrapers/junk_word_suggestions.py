"""
"Junk-word suggestions" (build_next 531). Show-time, read-only.

Lists words that show up in the titles of 5 or more ads you hid and in none of
the titles of ads you starred. A word like that may be a good junk word to
filter on. This only reports: it changes no settings, sends nothing, fetches
nothing and deletes nothing.
"""
import re
import sqlite3
import threading
import time

CACHE_SECS = 1800
MIN_HIDDEN = 5
MIN_LEN = 4
TOP = 15

STOPWORDS = frozenset("""
with this that have from your their there what when will would could should about after before
into over under only also just very more most some such than then them they these those been being
were each both other used like new sale selling want wanted need needs best offer offers obo
free shipping ship ships shipped local pickup pick only good great nice excellent condition
works working work tested perfect mint item items lot set pair see more look looks
and the for are not you our out all any can has had was its get got
""".split())

_WORD = re.compile(r"[a-z][a-z'\-]+")


def _words(title):
    """Distinct lowercase words in a title (letters only; numbers dropped)."""
    out = set()
    for w in _WORD.findall((title or "").lower()):
        w = w.strip("'-")
        if len(w) >= MIN_LEN and w not in STOPWORDS:
            out.add(w)
    return out


def suggest(hidden_titles, starred_titles, skip_words=None, min_hidden=MIN_HIDDEN, top=TOP):
    """Pure function. Returns [(word, hidden_count)], biggest count first, for
    words in >= min_hidden hidden titles and in zero starred titles."""
    skip = set()
    for s in (skip_words or ()):
        skip |= _words(s)
    starred = set()
    for t in starred_titles or ():
        starred |= _words(t)
    counts = {}
    for t in hidden_titles or ():
        for w in _words(t):
            counts[w] = counts.get(w, 0) + 1
    rows = [(w, n) for w, n in counts.items() if n >= min_hidden and w not in starred and w not in skip]
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows[:top]


def load_titles(conn):
    """Thin DB loader: (hidden_titles, starred_titles) from the seen table."""
    hidden = [r[0] for r in conn.execute("SELECT title FROM seen WHERE hidden = 1 AND title IS NOT NULL")]
    starred = [r[0] for r in conn.execute("SELECT title FROM seen WHERE favorite = 1 AND title IS NOT NULL")]
    return hidden, starred


def report(db_path, skip_words=None):
    conn = None
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=5)
        h, s = load_titles(conn)
        return [{"word": w, "count": n} for w, n in suggest(h, s, skip_words)]
    finally:
        if conn is not None:
            conn.close()


_cache = {"at": 0.0, "rows": [], "busy": False}


def cached_report(db_path, skip_words=None):
    """Page-safe: returns the last result at once, refreshes in a background thread."""
    def work():
        try:
            _cache["rows"] = report(db_path, skip_words)
        except Exception:
            pass
        finally:
            _cache["at"] = time.time()
            _cache["busy"] = False

    if not _cache["busy"] and time.time() - _cache["at"] > CACHE_SECS:
        _cache["busy"] = True
        threading.Thread(target=work, daemon=True).start()
    return _cache["rows"]
