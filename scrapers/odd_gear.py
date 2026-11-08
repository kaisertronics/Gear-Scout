"""Keeps synth / modular / CV-only boxes (Eurorack modules, "CV output" boxes) out of Home's
"New" and "Local" lists, unless a Telex List term names them. Nothing is deleted."""
import re

_ODD_TERMS = (
    r"eurorack", r"euro rack", r"modular synth\w*", r"cv output", r"cv outputs", r"cv/gate", r"cv gate",
    r"cv box", r"cv interface", r"vco", r"vcf", r"vca module", r"lfo module", r"lfo", r"doepfer",
    r"mutable instruments", r"make noise", r"intellijel", r"4ms", r"eurorack module",
    # DJ gear
    r"serato", r"rane sl\s?\d?", r"scratch live", r"turntables?", r"dj controllers?", r"dj\s*(?:&|and)\s*pa",
    # DAW controllers / control surfaces
    r"control surfaces?", r"daw controllers?", r"uf\s?[18]", r"uc\s?1", r"faderport", r"mackie control",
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


# Console parts: "Pair of Yamaha PM 1000 Modules" is a piece of a desk, not a whole console.
_PARTS_WORDS = re.compile(r"(?<![a-z0-9])(?:modules?|channel\s+strips?\s+only|console\s+parts?)(?![a-z0-9])", re.I)
_CONSOLE_GEAR = re.compile(
    r"(?<![a-z0-9])(?:yamaha\s+pm\s?-?\d+\w*|neve\s+console|ssl\s+console|ssl\s+sl\s?-?\d{4}|sl\s?-?4000"
    r"|api\s+console|trident|soundcraft|mackie|midas|allen\s*(?:&|and)\s*heath|harrison|amek)(?![a-z0-9])", re.I)
# 500-series / lunchbox modules are real studio gear, so they are never treated as console parts.
_LUNCHBOX = re.compile(r"500\s?-?\s?series|(?<![a-z0-9])500(?![a-z0-9])|lunch\s?box|(?<![a-z0-9])api\s?5\d\d\w?(?![a-z0-9])", re.I)


def is_console_module(l):
    t = l.get("title") or ""
    return bool(_PARTS_WORDS.search(t) and _CONSOLE_GEAR.search(t) and not _LUNCHBOX.search(t))


# DAW controllers / control surfaces: a Telex term that only names the brand ("ssl") must not
# rescue these; only a term that itself names a controller (e.g. "UF8", "control surface") does.
_CONTROL = re.compile(
    r"(?<![a-z0-9])(?:control\s+surfaces?|daw\s+controllers?|midi\s+controllers?|uf\s?-?[18]|uc\s?-?1"
    r"|faderport|mackie\s+control|nucleus\s?2?|avid\s+s[1-6])(?![a-z0-9])", re.I)


def is_control_surface(l):
    return bool(_CONTROL.search(l.get("title") or ""))


def _wanted_names_control(l):
    return any(_CONTROL.search(str(t or "")) for t in l.get("wanted") or [])


def drop_odd_gear(items, wanted=None, console_modules=False):
    """Returns items without synth/modular/CV-only boxes (and, when `console_modules`, console
    module / parts ads). Kept: starred, mic-focus hits (a "mic" key), and anything `wanted(item)`
    says a Telex term names. Never raises; on error the item is kept."""
    out = []
    for l in items:
        try:
            if is_control_surface(l) and not l.get("favorite") and not l.get("mic") \
                    and not _wanted_names_control(l):
                continue
            odd = is_odd_gear(l) or (console_modules and is_console_module(l))
            if l.get("favorite") or l.get("mic") or not odd or (wanted and wanted(l)):
                out.append(l)
        except Exception:
            out.append(l)
    return out
