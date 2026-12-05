"""Tube condenser mic ads that don't mention the power supply. Pure function on
stored title/description: no network, no database, sends nothing.
Returns the chip text, or '' when it is not a tube mic or the ad mentions a supply.
"""
import re

_TUBE_WORD = re.compile(r"\btubes?\b|\bvalve\b", re.I)
_TUBE_MODELS = re.compile(
    r"\bvanguard\s*v\s*-?\s*13\b|\bv13\b|\bgemini\s*(?:ii|2)\b|\bse\s*electronics\s*gemini\b"
    r"|\bu\s?-?47\b|\bu\s?-?67\b|\bu\s?-?87\b|\bc12\b|\bar-?47\b|\bt-?47\b|\bm\s?-?149\b|\bar-?51\b"
    r"|\bt-?14\b|\bt-?15\b|\bnt2\b|\bnt-?2a\b|\bvl\s*-?\s*[12]\b", re.I)
_MIC = re.compile(r"\bmic(?:rophone)?s?\b|\bcondenser\b", re.I)
_PSU = re.compile(r"power\s*-?\s*supply|\bpsu\b|\bp\.\s?s\.|\bsupply\b|\bcables?\b|\bpower\s*unit\b", re.I)

CHIP = "ask: power supply included?"


def tube_psu_note(title, description=None):
    t = str(title or "")
    d = str(description or "")
    text = t + " " + d
    if not t.strip():
        return ""
    if not (_MIC.search(text) or _TUBE_MODELS.search(t)):
        return ""
    if not (_TUBE_WORD.search(text) or _TUBE_MODELS.search(t)):
        return ""
    if _PSU.search(text):
        return ""
    return CHIP
