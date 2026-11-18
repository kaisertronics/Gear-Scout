"""Gold maker badge: a show-time tag for ads from AudioScape or Apollo (boutique gear
makers the owner stars most). Tag only: nothing is hidden, added, reordered or re-priced.
Universal Audio's Apollo interfaces (Twin, Solo, x4, x6, x8...) are NOT the boutique maker."""
import logging
import re

_AUDIOSCAPE = re.compile(r"\baudio\s?scape\b", re.I)
_APOLLO = re.compile(r"\bapollo\b", re.I)
# Only skip when the title clearly says Universal Audio (or UA); a bare "Apollo ..." still counts.
_UA = re.compile(r"\b(universal\s+audio|ua|apollo\s+(twin|solo|x\d+|quad|arrow|silver|black|16|8p?|4)\b|apollo\s+(interface|thunderbolt|usb))", re.I)


def gold_maker(title) -> str:
    """Return 'AudioScape' or 'Apollo' if the title is from a gold maker, else ''."""
    try:
        t = str(title or "")
        if _AUDIOSCAPE.search(t):
            return "AudioScape"
        if _APOLLO.search(t) and not _UA.search(t):
            return "Apollo"
    except Exception:
        logging.exception("gold maker match failed")
    return ""


def tag_gold_maker(items: list) -> list:
    """Return copies of matching items with gold_maker set. Any problem -> items unchanged."""
    try:
        out = []
        for x in items:
            try:
                m = gold_maker(x.get("title"))
                if m:
                    x = dict(x)
                    x["gold_maker"] = m
            except Exception:
                logging.exception("gold maker tag failed")
            out.append(x)
        return out
    except Exception:
        return items
