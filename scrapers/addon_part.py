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
# Item 241: trailing decoration ("**FREE SHIPPING**", "!!!", "- fast ship") must not defeat the end anchor.
_TRAIL_DECOR = re.compile(
    r"(?:[\s*\-!~=_.|]+|\b(?:free|fast)\s+(?:shipping|ship)\b|\bships?\s+(?:free|fast)\b)+$", re.I)


def _strip_decor(t):
    return _TRAIL_DECOR.sub("", t).strip()


# "w/" needs its own check because \b does not match after a slash.
_W_SLASH = re.compile(r"(?<!\w)w\s*/", re.I)


# Item 230: camera/tripod heads, mic boom arms / stands / shock mounts and "capsule for ..."
# replacement capsules are not mics. Show-time filter only (Home strips).
_PAN_HEAD = re.compile(r"\b(?:pan[\s-]?(?:and[\s-]?)?(?:tilt[\s-]?)?head|tripod|ball[\s-]?head|fluid[\s-]?head)\b", re.I)
_ARM_STAND = re.compile(
    r"\b(?:(?:boom|desk|mic|microphone|studio|broadcast|scissor)[\s-]*(?:mount(?:ed)?[\s-]*)?(?:boom[\s-]*)?arms?"
    r"|(?:mic|microphone|boom)[\s-]+stands?|shock[\s-]?mounts?)\b", re.I)
_CAPSULE_FOR = re.compile(r"\bcapsules?\s+for\b", re.I)


def home_accessory_junk(title):
    """True for tripod / pan heads, mic boom arms, stands and shock mounts, and replacement
    capsules ("capsule for ..."). A title bundling one with a mic ("SM7B with boom arm",
    "M147 with K47 capsule") is a full mic and stays."""
    t = (title or "").strip()
    if not t:
        return False
    if _outboard_part_only(t):
        return True
    if not (_PAN_HEAD.search(t) or _ARM_STAND.search(t) or _CAPSULE_FOR.search(t)):
        return False
    if not (_FULL_UNIT.search(t) or _W_SLASH.search(t)):
        return True
    # Item 232: "Boom arm and shock mount kit" - the bundle words only mean "full unit" when a
    # mic / preamp model word is also there (a real model like U87, SM7B, TLM 103, or "microphone").
    return not _MIC_WORD.search(_strip_accessory_words(t))


# Item 444: outboard parts that are not a whole unit ("Ward Beck M450 summing amp card",
# "Neve 8078 power supply only", "SSL rack ears only"). Whole units like "API 512c module"
# or "Neve 1073 DPA preamp" do not match.
_OUTBOARD_PART = re.compile(
    r"\b(?:(?:summing\s+)?amp(?:lifier)?\s+cards?|input\s+cards?|output\s+cards?|line\s+cards?|"
    r"replacement\s+cards?|spare\s+cards?|cards?\s+only|module\s+only|rack\s+ears?\s+only|"
    r"rack\s+ear\s+set|power\s+supply\s+only|psu\s+only)\b", re.I)
# A title that ends in a bare "card" (but not a computer / memory / audio-interface card).
_BARE_CARD_END = re.compile(r"\bcard\s*$", re.I)
_NOT_OUTBOARD_CARD = re.compile(
    r"\b(?:sound|audio|memory|sd|cf|compact\s*flash|pcie?|pci-?e|dsp|dante|network|video|graphics|gift|credit|"
    r"sim|usb|thunderbolt|madi|aes|adat|avb)\b", re.I)


def _outboard_part_only(t):
    s = _strip_decor(t)
    if _FULL_UNIT.search(s) or _W_SLASH.search(s):
        return False
    if _OUTBOARD_PART.search(s):
        return True
    return bool(_BARE_CARD_END.search(s) and not _NOT_OUTBOARD_CARD.search(s))


_MIC_WORD = re.compile(
    r"\b(?:mics?|microphones?|preamps?|pre-amps?|condenser|ribbon|dynamic|"
    r"[a-z]{1,4}[\s-]?\d{2,4}[a-z]{0,3}|[a-z]{1,4}\d[a-z]{0,3}\d*)\b", re.I)
# Part numbers of the accessory itself ("PSA1", "PH-22") must not count as a mic model.
_ACC_MODEL = re.compile(r"\b(?:psa\d|ph[\s-]?\d+|ms\d+|ma\d+|k&m\s*\d+|\d+\s*(?:mm|cm|in|inch|lb|ft))\b", re.I)


def _strip_accessory_words(t):
    t = _ARM_STAND.sub(" ", t)
    t = _PAN_HEAD.sub(" ", t)
    t = _CAPSULE_FOR.sub(" ", t)
    return _ACC_MODEL.sub(" ", t)


def addon_part(title):
    """True when the title is an option/expansion card itself or a lone connector part."""
    t = (title or "").strip()
    if not t:
        return False
    if _CARD.search(t):
        return not _FULL_UNIT.search(t)
    if _CONNECTOR.search(t):
        return not _GEAR.search(t)
    if _CAPSULE.search(_strip_decor(t)):
        return not (_FULL_UNIT.search(t) or _W_SLASH.search(t))
    return False
