"""Arrival inspection checklist for gear you bought and had shipped.

Static text only: no network, no database, sends nothing. Shown (collapsed)
under each item on the Flips / Bought page.
"""

ITEMS = (
    "Photograph the box before opening it (all sides, any dents or torn tape).",
    "Power-on test: plug it in and make sure it turns on and runs normally.",
    "Check every knob, button and channel.",
    "Compare the serial number to the one in the ad.",
    "Report any damage to the seller or shipper within the return window.",
)


def checklist() -> list:
    """The checklist lines, in order."""
    return list(ITEMS)


def checklist_text(title: str = "") -> str:
    """Plain-text copy version (numbered lines, ready to paste into Notes)."""
    head = "Arrival checklist" + (" - " + str(title).strip()[:80] if title and str(title).strip() else "")
    return head + "\n" + "\n".join("%d. %s" % (i, t) for i, t in enumerate(ITEMS, 1))
