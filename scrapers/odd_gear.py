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
