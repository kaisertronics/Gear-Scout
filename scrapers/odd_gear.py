"""Keeps synth / modular / CV-only boxes (Eurorack modules, "CV output" boxes) out of Home's
"New" and "Local" lists, unless a Telex List term names them. Nothing is deleted."""
import re

_ODD_TERMS = (
    r"eurorack", r"euro rack", r"modular synth\w*", r"cv output", r"cv outputs", r"cv/gate", r"cv gate",
    r"cv box", r"cv interface", r"vco", r"vcf", r"vca module", r"lfo module", r"lfo", r"doepfer",
    r"mutable instruments", r"make noise", r"intellijel", r"4ms", r"eurorack module",
    # DJ gear
    r"serato", r"rane sl\s?\d?", r"scratch live", r"turntables?", r"dj controllers?", r"dj\s*(?:&|and)\s*pa",
)
_ODD = re.compile(r"(?<![a-z0-9])(?:" + "|".join(_ODD_TERMS) + r")(?![a-z0-9])", re.I)


def is_odd_gear(l):
    return bool(_ODD.search(l.get("title") or ""))


# Side phrases: a Telex term that only appears inside one of these is not the main gear
# ("Legacy SSL Drivers", "works with SSL", "for SSL consoles"), so it doesn't count as wanted.
_SIDE = re.compile(
    r"(?:legacy\s+)?\S+\s+(?:drivers?|software|firmware)\b"
    r"|\b(?:compatible\s+with|works?\s+with|for(?!\s+sale\b))\b[^,;|()\-]*",
    re.I,
)


def wanted_by_main_gear(l):
    """True when a Telex term (l["wanted"]) matches the title outside any side phrase."""
    title = (l.get("title") or "")
    spans = [m.span() for m in _SIDE.finditer(title)]
    for t in l.get("wanted") or []:
        t = str(t or "").strip()
        if not t:
            continue
        for m in re.finditer(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", title, re.I):
            if not any(a <= m.start() and m.end() <= b for a, b in spans):
                return True
    return False


def drop_odd_gear(items, wanted=None):
    """Returns items without synth/modular/CV-only boxes. Kept: starred, mic-focus hits (a "mic"
    key), and anything `wanted(item)` says a Telex term names. Never raises; on error the item is kept."""
    out = []
    for l in items:
        try:
            if l.get("favorite") or l.get("mic") or not is_odd_gear(l) or (wanted and wanted(l)):
                out.append(l)
        except Exception:
            out.append(l)
    return out
