"""
"Nicknames in your stars" (show-time only, read-only).

Looks at the titles of ads the owner starred and picks out nickname pairs such
as "Advanced Audio CM12 (C12)" or "Foo 1176 aka Blue Stripe". Each pair gets a
suggested Telex term. It only suggests; it never changes the Telex list or
settings.
"""
import re
import sqlite3

CACHE_SECS = 3600
_cache = {"at": 0.0, "rows": [], "busy": False}

_JUNK = {
    "pair", "pairs", "mint", "tested", "new", "used", "nos", "rare", "vintage", "black", "white", "silver",
    "red", "blue", "green", "gold", "grey", "gray", "brown", "cream", "tan", "orange", "yellow", "purple",
    "pink", "chrome", "nickel", "working", "works", "broken", "repair", "serviced", "refurbished", "boxed",
    "box", "case", "read", "see", "pics", "photos", "obo", "offer", "offers", "shipping", "shipped", "free",
    "local", "pickup", "only", "each", "set", "kit", "demo", "open", "sold", "mono", "stereo", "pro", "like",
    "excellent", "good", "great", "clean", "perfect", "great condition", "good condition", "as is", "reduced",
    "firm", "trade", "trades", "qty", "ea", "pcs", "x2", "2x", "usa", "uk", "us", "eu", "v2", "mk2", "mkii",
    "rackmount", "rack", "tube", "solid state", "matched pair", "matched", "read description",
}
_MONTHS = {"jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec"}

_PAREN = re.compile(r"^(?P<lead>.*?\S)\s*[\(\[](?P<nick>[^()\[\]]{2,30})[\)\]]")
_AKA = re.compile(r"^(?P<lead>.*?\S)\s+(?:a\.k\.a\.?|aka|also called|also known as)\s+(?P<nick>[^,;|()\[\]\-/]{2,30})",
                  re.I)


def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", (s or "").lower())).strip()


def _bad_nick(nick):
    n = _norm(nick)
    if len(n) < 2 or n in _JUNK:
        return True
    words = n.split()
    if all(w in _JUNK or w in _MONTHS for w in words):
        return True
    if re.fullmatch(r"(19|20)\d\d", n) or re.fullmatch(r"\d{1,2}s", n) or re.fullmatch(r"\d{2,4}s", n):
        return True
    if re.fullmatch(r"[\d ]+", n):  # digits only (years, quantities, prices)
        return True
    if re.search(r"\d+\s*(ohm|hz|khz|db|v|w|mm|in|ft|\")\b", n):
        return True
    if any(w in ("available", "left", "avail", "in", "stock", "included", "incl", "with") for w in words):
        return True
    if "$" in nick or len(words) > 4:
        return True
    return False


def _model_tail(lead):
    """The model part of the text before the nickname: the last 1-3 words, ending
    with the last word that carries a digit when there is one."""
    words = lead.replace(",", " ").split()
    if not words:
        return ""
    idx = None
    for i in range(len(words) - 1, -1, -1):
        if re.search(r"\d", words[i]):
            idx = i
            break
    if idx is None:
        idx = len(words) - 1
    start = max(0, idx - 2)
    return " ".join(words[start:idx + 1]).strip(" -:")


def learn_nicknames(titles, existing_terms=()):
    """Pure function. titles: iterable of ad titles. existing_terms: Telex terms.
    Returns dicts {nickname, model, suggestion, count, example}, most-seen first."""
    existing = [_norm(t) for t in (existing_terms or []) if _norm(t)]
    found = {}
    for title in titles or []:
        if not title:
            continue
        t = str(title).strip()
        m = _AKA.match(t) or _PAREN.match(t)
        if not m:
            continue
        nick = m.group("nick").strip(" -:,.")
        lead = m.group("lead")
        if _bad_nick(nick):
            continue
        model = _model_tail(lead)
        nn, mn = _norm(nick), _norm(model)
        if not mn or nn == mn or nn in mn.split() or mn in nn:
            continue
        if any(nn == e or nn in e.split() or e in nn.split() for e in existing):
            continue
        # a nickname with no letter or digit mix and one short word is still fine; keep
        key = (nn, mn)
        rec = found.get(key)
        if rec:
            rec["count"] += 1
            continue
        found[key] = {"nickname": nick, "model": model, "suggestion": nick, "count": 1, "example": t}
    out = list(found.values())
    out.sort(key=lambda d: (-d["count"], d["nickname"].lower()))
    return out


def learn_from_db(conn, existing_terms=(), limit=20):
    rows = conn.execute("SELECT title FROM seen WHERE favorite = 1 AND title IS NOT NULL").fetchall()
    return learn_nicknames([r[0] for r in rows], existing_terms)[:limit]


def cached_report(db_path, terms=()):
    """Page-safe: returns the last result at once, refreshes in a background thread."""
    import threading
    import time
    terms = list(terms or [])

    def work():
        conn = None
        try:
            conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=5)
            _cache["rows"] = learn_from_db(conn, terms)
        except Exception:
            pass
        finally:
            if conn is not None:
                conn.close()
            _cache["at"] = time.time()
            _cache["busy"] = False

    if not _cache["busy"] and time.time() - _cache["at"] > CACHE_SECS:
        _cache["busy"] = True
        threading.Thread(target=work, daemon=True).start()
    return _cache["rows"]
