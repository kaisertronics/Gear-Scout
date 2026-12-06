"""UA plug-in licence note: a used Universal Audio interface/card whose ad says plug-ins are
included gets a one-line heads-up that the licences usually stay with the seller's account.
Stored text only; no network; never raises."""
import re

NOTE = "Heads up: UA plug-in licences usually stay with the seller's account, so ask whether they transfer."

_FIELDS = ("title", "description", "body", "desc", "text", "details")

_UA = re.compile(
    r"\b(?:universal\s+audio|uad(?:-?2)?|apollo|arrow|volt\s*\d|ox\b|ua\s*-?\s*(?:apollo|arrow|volt|\d{3,4}|twin|x\d|satellite|octo|solo|quad))",
    re.I,
)
_UA_WORD = re.compile(r"\bUA\b")
# interface / card hardware (UAD DSP cards, Apollo, Arrow, Volt, Twin, Satellite)
_HW = re.compile(
    r"\b(?:apollo|arrow|volt|twin|satellite|uad[\s-]?\d?|interface|dsp|pcie?|thunderbolt|firewire|usb)\b", re.I)
_PLUG = re.compile(
    r"(?:"
    r"plug[\s-]?ins?\s+(?:are\s+)?(?:included|incl\b|come|comes|transfer)"
    r"|(?:includes?|including|incl\.?|comes?\s+with|come\s+with|with|w/|w\s*/)\s+(?:the\s+|all\s+|free\s+|bundled\s+|some\s+|many\s+)*(?:uad\s+|ua\s+|universal\s+audio\s+)?plug[\s-]?ins?"
    r"|(?:uad\s+|ua\s+)?plug[\s-]?ins?\s+included"
    r")",
    re.I,
)
_NOT = re.compile(r"\b(?:no|without|w/o)\s+(?:uad\s+|ua\s+)?plug[\s-]?ins?\b", re.I)


def _text(listing):
    parts = []
    for k in _FIELDS:
        v = listing.get(k)
        if isinstance(v, str) and v.strip():
            parts.append(v)
    return " ".join(parts).replace("’", "'")


def applies(listing) -> bool:
    """True for a Universal Audio interface/card ad that says plug-ins are included."""
    try:
        if not isinstance(listing, dict):
            return False
        text = _text(listing)
        if not text:
            return False
        if not (_UA.search(text) or _UA_WORD.search(text)):
            return False
        if not _HW.search(text):
            return False
        if _NOT.search(text) and not re.search(r"plug[\s-]?ins?\s+included", text, re.I):
            return False
        return bool(_PLUG.search(text))
    except Exception:
        return False


BOX_NOTE = "Plug-ins usually don't transfer; the value is for the box."
_BOX_TITLE = re.compile(r"\b(apollo|uad)\b", re.I)
_BOX_SKIP = re.compile(r"cable|case|manual|software|download|licen[sc]e\s+only", re.I)


def apollo_box_note(listing):
    """Show-time note for Apollo/UAD hardware titles (not accessories / plug-in-only ads), or None."""
    try:
        if not isinstance(listing, dict) and not hasattr(listing, "get"):
            return None
        title = listing.get("title")
        if not isinstance(title, str) or not _BOX_TITLE.search(title):
            return None
        if _BOX_SKIP.search(title):
            return None
        return BOX_NOTE
    except Exception:
        return None


def note(listing):
    """The one-line note, or None."""
    return NOTE if applies(listing) else None
