"""Tag only: which Universal Audio interface generation a title names.

Reads the generation from the title ("Apollo Twin X Duo" -> "Apollo Twin X",
"Apollo Twin MkII Quad" -> "Apollo Twin MkII", "Apollo x6", "Apollo 8p", "Arrow").
Cards show a small tag. Nothing is hidden, re-priced or filtered. Volt is not included.
Pure function, no I/O. Returns the label text, or None when no generation can be read."""
import re

_APOLLO = re.compile(r"\bapollo\b", re.I)
_UA = re.compile(r"\b(?:universal\s+audio|uad|ua)\b", re.I)
_ARROW = re.compile(r"\barrow\b", re.I)
_TWIN = re.compile(r"\btwin\b", re.I)
_TWIN_X = re.compile(r"\btwin[\s-]*x\b", re.I)
_MK2 = re.compile(r"\b(?:mk|mark)[\s.-]*(?:ii|2|11|ll)\b", re.I)
_MK1 = re.compile(r"\b(?:mk|mark)[\s.-]*(?:i|1)\b", re.I)
_USB = re.compile(r"\busb\b", re.I)
_SOLO = re.compile(r"\bsolo\b", re.I)
_X_SERIES = re.compile(r"\bapollo[\s-]*x[\s-]*(16|8p|8|6|4)\b", re.I)
_RACK = re.compile(r"\bapollo[\s-]*(8p|8|16)\b", re.I)


def apollo_generation(title):
    """Generation label for a UA interface title, or None (not an Apollo/Arrow, or not readable)."""
    t = (title or "").strip()
    if not t:
        return None
    if _APOLLO.search(t):
        m = _X_SERIES.search(t)
        if m:
            return "Apollo x" + m.group(1).lower()
        if _TWIN.search(t):
            if _TWIN_X.search(t):
                return "Apollo Twin X"
            if _MK2.search(t):
                return "Apollo Twin MkII"
            if _USB.search(t):
                return "Apollo Twin USB"
            if _MK1.search(t):
                return "Apollo Twin MkI"
            return "Apollo Twin (generation not stated)"
        m = _RACK.search(t)
        if m:
            label = "Apollo " + m.group(1).lower()
            return label + " MkII" if _MK2.search(t) else label
        if _SOLO.search(t):
            return "Apollo Solo"
        return None
    if _ARROW.search(t) and _UA.search(t):
        return "Arrow"
    return None
