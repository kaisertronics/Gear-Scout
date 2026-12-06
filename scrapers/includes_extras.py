"""Spot ads that say the original case / power supply / box comes with the unit.

Pure text logic, no I/O. extras(title, description=None) -> "includes case + PSU" or None.
"""
import re

_NEG_BEFORE = r"(?:no|without|w/o|missing|lacks?|lacking|minus|empty|need|needs|not)\s+(?:the\s+|an?\s+|its\s+|original\s+|orig\.?\s+)*"

_CASE = r"(?:(?:original|orig\.?|hard|flight|road|rack|carrying|carry|travel|protective)\s+)+case\b|\bwith\s+(?:a\s+|its\s+|the\s+)?case\b|\bincl(?:udes?|uded|\.)?\s+(?:a\s+|the\s+)?case\b|\band\s+case\b|\+\s*case\b|\bcase\s+included\b|\bcomes\s+with\s+(?:a\s+|the\s+)?case\b"
_PSU = r"(?:\b(?:original\s+|orig\.?\s+)?(?:power\s+supply|power\s+adapter|power\s+adaptor|ac\s+adapter|wall\s+wart|power\s+cable|power\s+cord|psu)\b)"
_BOX = r"(?:original\s+box|orig\.?\s+box|\bin\s+(?:the\s+)?(?:original\s+)?box\b|\bwith\s+(?:the\s+)?box\b|\bboxed\b|\band\s+box\b|\bbox\s+included\b)"

_POS_CASE = re.compile(_CASE, re.I)
_POS_PSU = re.compile(_PSU, re.I)
_POS_BOX = re.compile(_BOX, re.I)

# an include cue is required for PSU/box/case words that could just be the item itself
_INCLUDE_CUE = re.compile(
    r"\b(?:includes?|included|including|incl\.?|comes?\s+with|w/|with|plus|and|\+|&|come\s+with)\b|\+|&",
    re.I,
)
_NEG_AFTER = re.compile(
    r"^\W*(?:only|not\s+included|not\s+incl|missing|sold\s+separately|not\s+inc|is\s+not|isn'?t|excluded|available\s+separately)\b",
    re.I,
)
_NEG_BEFORE_RE = re.compile(_NEG_BEFORE + r"$", re.I)
_FOR_AFTER = re.compile(r"^\W*(?:for|fits?|to\s+fit|compatible|replacement|repair|only)\b", re.I)


def _clean(m, text):
    """True if this match is not negated and not describing an accessory-for-sale."""
    before = text[max(0, m.start() - 30):m.start()]
    after = text[m.end():m.end() + 30]
    if _NEG_BEFORE_RE.search(before):
        return False
    if _NEG_AFTER.search(after) or _FOR_AFTER.search(after):
        return False
    # "case or box not included" style: negation right after a short "or X"
    if re.match(r"^\s*(?:or|/)\s*\w+\s+(?:not\s+included|missing|not\s+incl)", after, re.I):
        return False
    return True


def _has(rx, text, need_cue):
    for m in rx.finditer(text):
        if not _clean(m, text):
            continue
        if need_cue:
            before = text[max(0, m.start() - 40):m.start()]
            if not (_INCLUDE_CUE.search(before) or re.search(r"\b(?:with|incl\w*|plus)\b", m.group(0), re.I)):
                continue
        return True
    return False


def _is_accessory_title(title):
    """Title that starts with the accessory itself ('Pelican case', 'Power supply for ...')."""
    t = (title or "").strip().lower()
    return bool(re.match(
        r"^(?:(?:\w+\s+){0,2})(?:pelican\s+case|hard\s+case|flight\s+case|road\s+case|rack\s+case|case\b|power\s+supply|psu\b|power\s+adapter|power\s+cable|ac\s+adapter|wall\s+wart|box\b)", t
    )) and not re.search(r"\b(?:with|w/|incl\w*|plus|\+)\b", t)


def extras(title, description=None):
    title = title or ""
    if _is_accessory_title(title):
        return None
    text = title if not description else f"{title}\n{description}"
    text = re.sub(r"\s+", " ", str(text))
    found = []
    if _has(_POS_CASE, text, False):
        found.append("case")
    if _has(_POS_PSU, text, True):
        found.append("PSU")
    if _has(_POS_BOX, text, False):
        found.append("box")
    return "includes " + " + ".join(found) if found else None
