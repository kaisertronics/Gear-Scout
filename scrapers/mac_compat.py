"""Studio compatibility check, slice 1: a short Mac note for well-known audio interfaces.

Reads the TITLE ONLY (no network, no database) and says which connection the
interface uses and whether it plugs straight into a modern Mac. Conservative:
only well-known models, and "" whenever we are not sure (mics, preamps,
monitors, cables, cases, unknown models, USB Apollos). Nothing is hidden,
re-priced or filtered; this is a hint on the card.
Pure function, no I/O."""
import re

# Well-known interface families. Each is a regex on the lowercased title.
_FAMILY = re.compile(
    r"\bapollo[\s-]*(?:twin|solo|x[\s-]?(?:16|8p|8|6|4)|8p|8|16|quad|duo|arrow|silver|black)\b"
    r"|\b(?:ua|universal\s+audio)\b.{0,20}\barrow\b"
    r"|\bapollo\s+x\b"
    r"|\b(?:ua|universal\s+audio)\s+volt\s*(?:1|2|4|276|476p?)\b|\bvolt\s*(?:276|476p?)\b"
    r"|\bclarett\b|\bscarlett\b|\bsaffire\b|\bfocusrite\s+(?:2i2|4i4|solo|8i6|18i8|18i20|vocaster)\b"
    r"|\bmotu\s+(?:m2|m4|828|896|ultralite|traveler|audio\s+express|1248|16a|8a|624|24ai|\d+es)\b"
    r"|\brme\s+(?:babyface|fireface|ufx|ucx|digiface|madiface)\b|\bfireface\b|\bbabyface\b"
    r"|\bantelope(?:\s+audio)?\s+(?:zen|discrete|orion|goliath|axino|amari)\b"
    r"|\bpresonus\s+(?:studio\s*\d{2,4}c?|audiobox|firestudio|quantum|firebox)\b|\bfirestudio\b"
    r"|\bapogee\s+(?:duet|quartet|ensemble|symphony|one)\b"
    r"|\baudient\s+(?:id\s?\d+|evo\s?\d+)\b", re.I)

# Words that mean it is an accessory, not the interface itself.
_NOT_BOX = re.compile(
    r"\b(?:case|cover|stand|cable|cables|psu|power\s+supply|adapter|adaptor|manual|"
    r"empty\s+box|box\s+only|rack\s+ears|flight\s+case|microphone|mic\b|monitors?|speakers?|"
    r"headphones?|knob|faceplate)\b", re.I)

_FW = re.compile(r"\bfire[\s-]?wire\b|\bfw[\s-]?(?:400|800)\b|\b1394\b|\bfireface\s*(?:400|800)\b"
                 r"|\bfirestudio\b|\bfirebox\b|\bsaffire\s+pro\b", re.I)
_TB3 = re.compile(r"\b(?:thunderbolt|tb)[\s-]?[34]\b", re.I)
_TB2 = re.compile(r"\b(?:thunderbolt|tb)[\s-]?2\b", re.I)
_TB1 = re.compile(r"\b(?:thunderbolt|tb)[\s-]?1\b", re.I)
_TB = re.compile(r"\bthunderbolt\b|\btb\b", re.I)
_USBC = re.compile(r"\busb[\s-]?c\b", re.I)
_USB = re.compile(r"\busb\b", re.I)

_FW_NOTE = "FireWire: needs Thunderbolt-to-FireWire adapters, no support on recent macOS"
_TB1_NOTE = "Thunderbolt 1: needs an adapter on a newer Mac and older macOS support"
_TB2_NOTE = "Thunderbolt 2: needs a Thunderbolt 3 to 2 adapter on a newer Mac"
_TB3_NOTE = "Thunderbolt 3: plugs straight into a modern Mac"
_USBC_NOTE = "USB-C: plugs straight into a modern Mac"
_USB_NOTE = "USB: works on a Mac, may need a USB-A to USB-C adapter"

_APOLLO = re.compile(r"\bapollo\b", re.I)
_TWIN = re.compile(r"\btwin\b", re.I)
_TWIN_X = re.compile(r"\btwin[\s-]*x\b", re.I)
_MK2 = re.compile(r"\b(?:mk|mark)[\s.-]*(?:ii|2)\b", re.I)
_MK1 = re.compile(r"\b(?:mk|mark)[\s.-]*(?:i|1)\b|\b1st\s*gen(?:eration)?\b|\bfirst\s*gen(?:eration)?\b", re.I)
_X_SERIES = re.compile(r"\bapollo[\s-]*x[\s-]?(?:16|8p|8|6|4)\b", re.I)
_ARROW = re.compile(r"\barrow\b", re.I)
_SOLO = re.compile(r"\bsolo\b", re.I)
_SCARLETT_NEW = re.compile(r"\b(?:3rd|third|4th|fourth)[\s-]*gen|\bgen[\s-]*[34]\b|\b[34]th\s*gen", re.I)
_SCARLETT_OLD = re.compile(r"\b(?:1st|first|2nd|second)[\s-]*gen|\bgen[\s-]*[12]\b", re.I)


def _apollo(t):
    """Apollo / Arrow: only say something when the title makes the connection clear."""
    if _FW.search(t):
        return _FW_NOTE
    if re.search(r"\busb\b", t) and not _TB.search(t):
        return ""  # Apollo USB models have their own Mac/Windows limits; stay quiet
    if _X_SERIES.search(t) or _ARROW.search(t) or _TWIN_X.search(t):
        return _TB3_NOTE
    if _SOLO.search(t) and _TB.search(t):
        return _TB3_NOTE
    if _TWIN.search(t):
        if _MK2.search(t):
            return "Apollo Twin MkII: Thunderbolt 2, needs a Thunderbolt 3 to 2 adapter on a newer Mac"
        if _MK1.search(t):
            return "Apollo Twin (1st gen): Thunderbolt 1, needs an adapter on a newer Mac and older macOS support"
    return ""


def note(title):
    """One short line about the connection and Mac support, or "" when not a well-known interface."""
    try:
        t = " ".join(str(title or "").lower().split())
        if not t or not _FAMILY.search(t) or _NOT_BOX.search(t):
            return ""
        if _APOLLO.search(t) or _ARROW.search(t):
            return _apollo(t)
        if _FW.search(t):
            return _FW_NOTE
        if _TB1.search(t):
            return _TB1_NOTE
        if _TB2.search(t):
            return _TB2_NOTE
        if _TB3.search(t):
            return _TB3_NOTE
        if re.search(r"\bclarett\b", t):
            if _USBC.search(t) or re.search(r"clarett\s*(?:\+|plus)", t):
                return _USBC_NOTE
            if _TB.search(t):
                return "Clarett Thunderbolt (original): needs Thunderbolt adapters on a newer Mac"
            return ""
        if _TB.search(t):
            return "Thunderbolt: check the version; Thunderbolt 1 or 2 needs an adapter on a newer Mac"
        if _USBC.search(t):
            return _USBC_NOTE
        if re.search(r"\bscarlett\b", t):
            if _SCARLETT_NEW.search(t):
                return _USBC_NOTE
            if _SCARLETT_OLD.search(t):
                return "USB 2: works on a Mac, needs a USB-A to USB-C cable or adapter"
            return "USB: works on a Mac, older generations need a USB-A to USB-C adapter"
        if re.search(r"\b(?:ua\s+|universal\s+audio\s+)?volt\s*(?:1|2|4|276|476p?)\b", t):
            return _USBC_NOTE
        if re.search(r"\bmotu\s+m[24]\b|\bpresonus\s+studio\s*\d{2,4}c\b", t):
            return _USBC_NOTE
        if _USB.search(t):
            return _USB_NOTE
        return ""
    except Exception:
        return ""
