"""Model words from starred ads that no Telex term covers yet. Display-only; never edits settings."""
from __future__ import annotations

import re
from collections import Counter

_FILLER = set("""microphone microphones mic mics tube tubes vintage used mint condenser pair black silver with case
shockmount shock mount mounts power supply cable cables excellent great good condition original boxed
works working tested free shipping ship new like open stereo mono audio studio recording professional
large small diaphragm dynamic ribbon preamp compressor interface monitor monitors speaker speakers
from this that very rare only head bundle package stand pack matched set white silver gold chrome
nickel included includes extras clean perfect guitar bass drum pedal analog digital channel""".split())

_WORD = re.compile(r"[a-z0-9][a-z0-9\-]*")


def _words(title) -> set:
    out = set()
    for w in _WORD.findall(str(title or "").lower()):
        w = w.strip("-")
        if len(w) < 3 or w in _FILLER:
            continue
        if any(c.isdigit() for c in w):
            if any(c.isalpha() for c in w) or len(w) >= 3:
                out.add(w)
        elif len(w) >= 4:
            out.add(w)
    return out


def suggest(starred_titles, telex_terms, limit=10) -> list:
    """Return up to `limit` words, most-starred first, ties alphabetical."""
    terms = [str(t).lower() for t in (telex_terms or []) if str(t).strip()]
    counts = Counter()
    for t in starred_titles or []:
        counts.update(_words(t))
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    out = []
    for w, _n in ranked:
        if any(w in t for t in terms):
            continue
        out.append(w)
        if len(out) >= limit:
            break
    return out
