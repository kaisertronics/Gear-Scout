"""Does the seller mention the original box, receipt or papers? (tag only, show-time).

Pure text check: nothing is stored, sent or filtered out.
"""
import re

_NEG = r"(?<!\bno\s)(?<!\bnot\s)(?<!\bwithout\s)(?<!\bmissing\s)(?<!\blost\s)(?<!\bno\sorig\s)(?<!\bno\soriginal\s)"

_PHRASES = [
    r"\b(?:original|orig\.?|factory)\s+(?:box(?:es)?|packaging|papers|paperwork|receipts?|invoice)\b",
    r"\b(?:in|with|w/)\s+(?:the\s+)?box\b(?!\s+of\b)",
    r"\bbox\s*(?:and|&|\+|/)\s*(?:papers|paperwork|receipts?|manuals?)\b",
    r"\bpaperwork\b",
    r"\breceipts?\b",
    r"\bcase\s+candy\b",
    r"\bboxed\s+with\s+(?:papers|receipt)\b",
]
_RES = [re.compile(_NEG + p, re.I) for p in _PHRASES]


def box_papers(title, description=None):
    """True when the title or description mentions original box/receipt/papers/case candy."""
    try:
        text = " ".join(str(x) for x in (title, description) if x)
        if not text:
            return False
        return any(r.search(text) for r in _RES)
    except Exception:
        return False
