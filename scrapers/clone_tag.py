"""Tag only: a title with "DIY", "DIYRE", "clone", "kit" or "style" next to a famous brand or
model name is a clone or build kit, not the original. Nothing is hidden; the card just says so
and skips the used-value comparison to the real thing."""
import re

_BRAND = (
    r"ssl|solid\s+state\s+logic|neve|api|1073|1176|1084|la-?2a|la-?3a|pultec|eq[ps]-?1a|fairchild|"
    r"distressor|manley|telefunken|neumann|u-?47|u-?67|u-?87|c-?12|tlm|urei|teletronix|"
    r"universal\s+audio|focusrite\s+isa|api\s*500|2500|g\s*bus|bus\s+compressor|"
    r"vintech|chandler|emi|trident|helios|studer|ampex"
)
_BRAND_RE = re.compile(r"(?<![a-z0-9])(?:" + _BRAND + r")(?![a-z0-9])", re.I)
# DIY / clone / style are clear on their own; "kit" only counts as a build kit.
_CLONE = re.compile(r"\b(?:diy(?:re)?|clones?|(?:\w+[\s-]+)?style[ds]?|inspired)\b", re.I)
_KIT = re.compile(
    r"\b(?:diy|build|assembly|pcb|unbuilt|partial|unassembled|bare)\s+kit\b"
    r"|\bkit\s+(?:build|version)\b",
    re.I,
)
_NOT_ORIGINAL_STYLE = re.compile(r"\b(?:studio|vintage|classic|new|old)[\s-]+style\b", re.I)


def looks_like_clone(title):
    """True when the title has a DIY/clone/kit/style word together with a known brand cue."""
    t = title or ""
    if not _BRAND_RE.search(t):
        return False
    t2 = _NOT_ORIGINAL_STYLE.sub(" ", t)
    return bool(_CLONE.search(t2) or _KIT.search(t2))
