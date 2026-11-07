"""Suggest sharper Telex terms: for each broad one-word term in the Telex list,
brand+model terms taken from the owner's starred listings. Pure logic, no I/O."""
import re
from typing import Callable, Optional

MAX_SUGGESTIONS = 6


def _default_term_for(title: str) -> Optional[str]:
    from scrapers.enrich import model_query, title_query
    q = model_query(title)
    if q:
        return q.strip()
    words = (title_query(title) or "").split()
    return " ".join(words[:4]) or None


def suggest_terms(telex_terms, starred_titles, term_for: Optional[Callable[[str], Optional[str]]] = None,
                  limit: int = MAX_SUGGESTIONS) -> list[dict]:
    """Returns [{broad, term, title}]. `title` is the starred title the term came
    from (the add-from-listing route derives the same term from it)."""
    term_for = term_for or _default_term_for
    have = {str(t).strip().lower() for t in (telex_terms or []) if str(t).strip()}
    broad_terms = [t for t in dict.fromkeys(str(t).strip() for t in (telex_terms or []))
                   if t and len(t.split()) == 1 and "," not in t]
    out, seen = [], set()
    for broad in broad_terms:
        pat = re.compile(r"(?<![a-z0-9])" + re.escape(broad.lower()) + r"(?![a-z0-9])")
        for title in starred_titles or []:
            if not title or not pat.search(str(title).lower()):
                continue
            try:
                term = (term_for(str(title)) or "").strip()
            except Exception:
                continue
            key = term.lower()
            if not term or key in have or key in seen or key == broad.lower():
                continue
            if not pat.search(key):
                continue  # the specific term must still be about the broad word
            seen.add(key)
            out.append({"broad": broad, "term": term, "title": str(title)})
            if len(out) >= limit:
                return out
    return out


# Words that are a kind of gear, not a maker; never treated as a brand.
_GENERIC = {"compressor", "preamp", "mic", "microphone", "eq", "equalizer", "limiter", "interface",
            "monitor", "monitors", "speaker", "speakers", "console", "mixer", "synth", "pedal",
            "tape", "tube", "vintage", "channel", "strip", "outboard", "rack", "ribbon", "condenser"}
HEALTH_MAX = 8


def brand_only_terms(telex_terms) -> list[str]:
    """Wanted-list entries that are just a maker name (one or two words, no digits,
    no commas), e.g. 'ssl' or 'phoenix audio'."""
    out = []
    for t in dict.fromkeys(str(t).strip() for t in (telex_terms or [])):
        words = t.split()
        if not t or "," in t or not 1 <= len(words) <= 2 or any(ch.isdigit() for ch in t):
            continue
        if any(w.lower() in _GENERIC for w in words):
            continue
        out.append(t)
    return out


def suggest_brand_models(telex_terms, titles, term_for: Optional[Callable[[str], Optional[str]]] = None,
                         limit: int = HEALTH_MAX) -> list[dict]:
    """For brand-only wanted terms (one or two words), brand+model terms taken from
    `titles` (starred listings, search history). The suggested term must still
    contain the brand and a model-looking word (one with a digit). One suggestion
    per brand first, so every brand gets a turn. Returns [{broad, term, title}]."""
    term_for = term_for or _default_term_for
    have = {str(t).strip().lower() for t in (telex_terms or []) if str(t).strip()}
    per_brand, seen = [], set()
    for brand in brand_only_terms(telex_terms):
        pat = re.compile(r"(?<![a-z0-9])" + r"\s+".join(re.escape(w) for w in brand.lower().split()) + r"(?![a-z0-9])")
        found = []
        for title in titles or []:
            if not title or not pat.search(str(title).lower()):
                continue
            try:
                term = " ".join((term_for(str(title)) or "").split())
            except Exception:
                continue
            key = term.lower()
            if not term or key in have or key in seen or not pat.search(key):
                continue
            if not any(ch.isdigit() for ch in key.replace(brand.lower(), "")):
                continue  # still no model number: not sharper
            seen.add(key)
            found.append({"broad": brand, "term": term, "title": str(title)})
        per_brand.append(found)
    out = []
    for rnd in range(3):  # up to 3 per brand, round-robin
        for found in per_brand:
            if rnd < len(found) and len(out) < limit:
                out.append(found[rnd])
    return out
