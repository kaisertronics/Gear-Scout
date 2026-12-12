"""Item 603: known-fake check by model. Show-time only; sends nothing.

copies_common_note(title) returns a short warning when the title names a model
that is commonly copied, else None.
"""
import re

_BASE = "Copies are common: ask for a serial-plate photo"

# (compiled pattern, model-specific phrase or "")
_TABLE = [
    (re.compile(r"(?<![a-z0-9])u\s?-?87(?:\s?ai)?(?![a-z0-9])|(?<![a-z0-9])u87ai(?![a-z0-9])", re.I), "Neumann U87"),
    (re.compile(r"(?<![a-z0-9])tlm\s?-?103(?![a-z0-9])", re.I), "Neumann TLM 103"),
    (re.compile(r"(?<![a-z0-9])sm\s?-?7\s?b(?![a-z0-9])", re.I), "Shure SM7B"),
    (re.compile(r"(?<![a-z0-9])1176(?:\s?ln)?(?![a-z0-9])", re.I), "1176 clones are everywhere"),
    (re.compile(r"(?<![a-z0-9])(?:ela\s?m\s?-?251|u\s?-?47)(?![a-z0-9])", re.I), "Telefunken-labelled tube mics are often clones"),
]
_TELEFUNKEN = re.compile(r"telefunken", re.I)


def copies_common_note(title):
    t = title or ""
    if not isinstance(t, str) or not t.strip():
        return None
    for pat, what in _TABLE:
        if pat.search(t):
            if what.startswith("Telefunken") and not _TELEFUNKEN.search(t):
                continue
            return _BASE
    return None
