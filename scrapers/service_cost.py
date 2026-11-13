"""Rough 'may need about $X of service' hint for vintage / untested studio gear.
Show-time only: reads the title/description text, no network, no DB changes."""
import re

_AGE = re.compile(
    r"\b(?:vintage|pre-?war|antique|(?:19[0-8]\d)s?|[5-8]0'?s|'[5-8]0s)\b", re.I)
_DECADE_WORD = re.compile(r"\b(?:19)?[5-8]0s\b", re.I)
_FAKE_VINTAGE = re.compile(
    r"\bvintage[\s-]*(?:style|inspired|voiced|series|collection|tone|sound|vibe|reissue|re-?issue)\b", re.I)
_CONDITION = re.compile(
    r"\b(?:untested|not\s+tested|as[\s-]is|for\s+parts|parts\s+or\s+repair|for\s+repair|"
    r"needs?\s+(?:work|repair|service|recap|tubes?|a\s+recap|restoration)|"
    r"not\s+working|doesn'?t\s+work|sold\s+as\s+is|project\s+unit)\b", re.I)
_CABLE = re.compile(
    r"\b(?:cables?|cords?|snake|patch\s*bay|adapters?|stands?|cases?|bags?|pop\s*filter)\b", re.I)
_RIBBON = re.compile(r"\bribbons?\b|\bbeyer\s*m\s*160\b|\bm160\b|\bm500\b|\bra[ck]a\b|\b44-?bx\b|\b77-?dx\b|\bbr-?1\b", re.I)
_TUBE = re.compile(
    r"\btubes?\b|\bvalves?\b|\bla-?2a\b|\bpultec\b|\bu-?47\b|\bu-?67\b|\bc-?12\b|\bela\s*m\b|\bfairchild\b|\bvari-?mu\b|\bopto\b", re.I)
_MIC = re.compile(r"\bmic(?:rophone)?s?\b|\bu-?47\b|\bu-?67\b|\bc-?12\b|\bela\s*m\b|\b251\b|\bu-?87\b", re.I)
_PROC = re.compile(
    r"\b(?:compressors?|limiters?|eq|equali[sz]ers?|pre-?amps?|channel\s*strip|1176|la-?2a|pultec|"
    r"neve|api|ssl|console|mixer|mixing\s*desk|reverb|echo|tape|reel|machine|"
    r"mic\s*pre|outboard|fairchild|teletronix|urei|telefunken|siemens|ampex|studer|revox|ur?ei)\b", re.I)


def _range(lo, hi, what):
    return f"May need ~${lo}-${hi} of service ({what})"


def service_hint(title, description=""):
    """Return a short plain-English service-cost line, or None."""
    try:
        text = f"{title or ''} {description or ''}".strip()
        if not text:
            return None
        ttl = str(title or "")
        if _CABLE.search(ttl) and not (_MIC.search(ttl) or _PROC.search(ttl)):
            return None
        clean = _FAKE_VINTAGE.sub(" ", text)
        age = bool(_AGE.search(clean) or _DECADE_WORD.search(clean))
        cond = bool(_CONDITION.search(text))
        ribbon = bool(_RIBBON.search(text))
        tube = bool(_TUBE.search(text))
        mic = bool(_MIC.search(text))
        proc = bool(_PROC.search(text))
        if not (age or cond):
            return None
        if not (ribbon or tube or mic or proc):
            return None  # not clearly studio audio gear
        # Condition-only wording needs a tube/ribbon/vintage cue so plain "as is" gear stays quiet.
        if not age and not (ribbon or tube):
            return None
        if ribbon and mic:
            return _range(150, 300, "new ribbon")
        if ribbon:
            return _range(150, 300, "new ribbon")
        if tube and mic:
            return _range(100, 250, "tubes, caps")
        if tube and (proc or age):
            return _range(150, 400, "recap, tubes")
        if age and mic:
            return _range(100, 250, "cleanup, capsule check")
        if cond:
            return _range(100, 250, "untested, unknown")
        return _range(100, 250, "old caps, pots")
    except Exception:
        return None
