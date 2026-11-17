"""Tag only: "Add-on part, not the main unit".

A title that is itself an option/expansion card ("Yamaha MY16-AE optional card",
"Dante card") or a lone connector part ("Neutrik NC3FXX connector") is not the
main piece of gear, so a used value for the main unit does not apply. Cards show
a small tag and skip the used-value lines. Nothing is hidden, re-priced or
filtered. "with card installed" / "includes card" titles are full units and stay
untagged. Pure function, no I/O."""
import re

_CARD = re.compile(
    r"\b(?:optional\s+card|options?\s+card|expansion\s+card|expansion\s+module|dante\s+card|option\s+board)\b", re.I)
# Words that say the card comes with / is inside a full unit.
_FULL_UNIT = re.compile(
    r"\b(?:with|w/|w|includes?|including|inc|installed|equipped|loaded|populated|comes|plus|and)\b|\+", re.I)

_CONNECTOR = re.compile(
    r"\b(?:nc3[mf]{1,2}[a-z0-9]*|(?:xlr|neutrik|speakon|trs|ts|1/4|quarter[\s-]inch)\s+(?:male\s+|female\s+)?(?:connectors?|plugs?|jacks?))\b",
    re.I)
# A real piece of gear named alongside means it is not a lone part.
_GEAR = re.compile(
    r"\b(?:mixer|mixing|console|preamp|pre-?amp|compressor|interface|microphone|mic|speaker|monitor|amp|amplifier|"
    r"snake|rack|case|cable\s+kit|lot|bundle|x32|m32|ql[15]|cl[15])\b", re.I)

# A title that ENDS in "capsule" / "capsule only" is the replacement capsule itself.
_CAPSULE = re.compile(r"\bcapsules?(?:\s+only)?\s*[.!)]*\s*$", re.I)
# "w/" needs its own check because \b does not match after a slash.
_W_SLASH = re.compile(r"(?<!\w)w\s*/", re.I)


def addon_part(title):
    """True when the title is an option/expansion card itself or a lone connector part."""
    t = (title or "").strip()
    if not t:
        return False
    if _CARD.search(t):
        return not _FULL_UNIT.search(t)
    if _CONNECTOR.search(t):
        return not _GEAR.search(t)
    if _CAPSULE.search(t):
        return not (_FULL_UNIT.search(t) or _W_SLASH.search(t))
    return False
