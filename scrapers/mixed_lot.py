"""Tag only: "Mixed lot or no model named".

A title that names 2+ known brands but no model ("Motu, DBX,Alesis Rack Gear"),
or is just a generic item with no brand and no model ("12 Channel Mixing Board"),
cannot be compared with a used value. Cards show a small tag and skip the
used-value line. Nothing is hidden, re-priced or filtered. Pure function, no I/O."""
import re

_BRANDS = [
    "api", "neve", "ssl", "dbx", "urei", "teletronix", "universal audio", "ua", "empirical labs", "chandler",
    "manley", "avalon", "focusrite", "presonus", "motu", "alesis", "behringer", "mackie", "tascam", "apogee",
    "universal", "rme", "lexicon", "eventide", "tc electronic", "tc helicon", "drawmer", "joemeek", "art",
    "aphex", "symetrix", "bellari", "golden age", "warm audio", "heritage audio", "lindell", "rupert neve",
    "audient", "steinberg", "roland", "yamaha", "korg", "akai", "m-audio", "samson", "fostex", "digidesign",
    "avid", "midas", "allen & heath", "allen and heath", "soundcraft", "peavey", "crown", "shure", "akg",
    "sennheiser", "neumann", "rode", "audio-technica", "audio technica", "electro-voice", "beyerdynamic",
    "genelec", "adam", "yamaha", "krk", "jbl", "event", "maudio", "dangerous", "summit", "millennia",
    "grace", "great river", "pultec", "retro", "tube-tech", "buzz audio", "elysia", "rolls", "ibanez",
    "boss", "zoom", "line 6", "native instruments", "arturia", "presonus", "sm pro", "ebtech", "radial",
]
_BRAND_RE = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(b) for b in sorted(set(_BRANDS), key=len, reverse=True)) + r")(?![a-z0-9])", re.I)

# Words that make a title a generic item ("mixing board", "rack gear").
_GENERIC = re.compile(
    r"\b(?:mixing\s+board|mixing\s+console|mixer|console|rack\s+gear|rack\s+equipment|studio\s+gear|audio\s+gear|"
    r"recording\s+gear|pro\s+audio|preamp|pre-?amp|compressor|equalizer|eq|interface|speakers?|monitors?|"
    r"microphones?|mics?|effects?|processor|amp|amplifier|keyboard|synth|synthesizer|drum\s+machine|"
    r"outboard\s+gear|lot|bundle|gear)\b", re.I)
# A model-looking token: letters and digits together (VT-737SP, LA-2A, SM57, 1176) or a 3+ digit number.
_MODEL = re.compile(r"\b(?:[a-z]{1,6}[\s-]?\d{1,4}[a-z0-9]*|\d{1,3}[a-z]{1,3}\b|\d{3,5})\b", re.I)
_CHANNELS = re.compile(r"\b\d{1,3}[\s-]*(?:channel|ch|track|input|inputs|space|pin)\b", re.I)


def mixed_lot(title):
    """True when the title names 2+ brands and no model, or is a generic item with no brand and no model."""
    t = (title or "").strip()
    if not t:
        return False
    brands = {m.group(1).lower() for m in _BRAND_RE.finditer(t)}
    # Remove brands and counts like "12 channel" before looking for a model token.
    rest = _CHANNELS.sub(" ", _BRAND_RE.sub(" ", t))
    has_model = bool(_MODEL.search(rest))
    if len(brands) >= 2:
        return not has_model
    if not brands:
        return not has_model and bool(_GENERIC.search(t))
    return False


# ---- "Lot of several items": two models joined by and / & / + (tag only, stored title only) ----
_JOIN = re.compile(r"\s+(?:and|&)\s+|\s*\+\s*", re.I)
_UNIT = re.compile(r"^\d+(?:\.\d+)?(?:mm|cm|ft|in|inch|v|w|hz|khz|gb|tb|pin|ch|u|k|x|pk|pack)$", re.I)
# Words that make "X and <word>" an accessory or filler, not a second item.
_NOT_ITEM = {
    "case", "cases", "stand", "stands", "cable", "cables", "cord", "mount", "mounts", "shock", "spider", "power",
    "supply", "psu", "box", "pop", "filter", "original", "free", "shipping", "the", "a", "an", "extra", "more",
    "mic", "mics", "microphone", "hard", "soft", "gig", "bag", "clip", "clips", "manual", "manuals", "accessories",
    "warranty", "receipt", "papers", "cover", "windscreen", "pad", "pads", "tube", "tubes", "rack", "ears",
    "boom", "arm", "bracket", "adapter", "software", "license", "cd", "dvd", "works", "good", "great", "excellent",
    "mint", "pickup", "local", "obo", "offers", "trades", "trade", "more", "other", "others", "much",
}


def _clean(tok):
    return (tok or "").strip(" ,.;:()[]\"'!?*#")


def _model_like(tok):
    """Letters+digits together (SM57, U87, LA-2A) or a plain 3+ digit number (4400); not a size/unit."""
    t = _clean(tok)
    if not t or _UNIT.match(t):
        return False
    if re.fullmatch(r"\d{3,5}", t):
        return True
    return bool(re.search(r"[a-z]", t, re.I) and re.search(r"\d", t) and re.fullmatch(r"[A-Za-z0-9\-/]+", t))


# "4 Earthworks DM20", "Set of 3 Neumann U87", "2x Neve 1073": a count of 2-20 before a brand/name + model.
_QTY = re.compile(r"^(?:(?:set|lot|bundle|group)\s+of\s+)?(\d{1,2})\s*x?\s+(\S+)(?:\s+(\S+))?", re.I)
_QTY_SKIP = {"channel", "channels", "ch", "track", "tracks", "input", "inputs", "space", "pin", "band", "way",
             "pack", "piece", "pc", "pcs", "tube", "tubes", "slot", "slots", "rack", "unit", "units", "series"}


def _quantity_lot(t):
    m = _QTY.match(t)
    if not m:
        return False
    try:
        n = int(m.group(1))
    except ValueError:
        return False
    if n < 2 or n > 20:
        return False
    w1 = _clean(m.group(2))
    w2 = _clean(m.group(3) or "")
    if not w1 or w1.lower() in _QTY_SKIP:
        return False
    if _model_like(w1):
        return True  # "2 SM57", "4 U87"
    if not w2 or not _model_like(w2):
        return False
    if w1.lower() in _QTY_SKIP:
        return False
    return bool(_BRAND_RE.fullmatch(w1) or (w1[0].isupper() and w1.isalpha()))


# Count after the model: "Pre-73 MKIII (3-pack)", "Pre-73 3 pack", "Pre-73 x3", "Pre-73 set of 3".
_TRAIL_QTY = re.compile(
    r"(?<![\w.\-])(\d{1,2})[\s\-]?pack(?![\w])"
    r"|(?<![\w.\-])x(\d{1,2})(?![\w\-]|\.\d)"
    r"|(?<!\w)set\s+of\s+(\d{1,2})(?![\w\-]|\.\d)",
    re.I)


def _trailing_qty(t):
    """Count (2-20) found after the start of the title, else None."""
    for m in _TRAIL_QTY.finditer(t):
        if m.start() == 0:
            continue
        try:
            n = int(next(g for g in m.groups() if g))
        except (StopIteration, ValueError):
            continue
        if 2 <= n <= 20:
            return n
    return None


def quantity_count(title):
    """The count (2-20) when the title is a quantity lot like "4 Earthworks DM20"
    (or ends with "(3-pack)" / "x3"), else None."""
    t = (title or "").strip()
    if not t:
        return None
    if not _quantity_lot(t):
        return _trailing_qty(t)
    m = _QTY.match(t)
    try:
        return int(m.group(1))
    except (AttributeError, ValueError):
        return None


def lot_of_several(title):
    """True when the title names 2+ models joined by "and", "&" or "+", or starts with a count of
    2-20 before a brand/model ("4 Earthworks DM20").

    The word before the joiner must look like a model (letters+digits). The word after must be
    another model, or a Capitalised name word that is not accessory wording ("4400 and Titan").
    "Mic and Stand", "Rack and Pinion", "Allen & Heath", "U87 and Case" do not count."""
    t = (title or "").strip()
    if not t:
        return False
    if _quantity_lot(t):
        return True
    if _trailing_qty(t):
        return True
    parts = _JOIN.split(t)
    for left, right in zip(parts, parts[1:]):
        lt = left.split()
        rt = right.split()
        if not lt or not rt or not _model_like(lt[-1]):
            continue
        r = _clean(rt[0])
        if _model_like(r):
            return True
        if len(r) >= 3 and r[0].isupper() and r[1:].islower() and r.isalpha() and r.lower() not in _NOT_ITEM:
            return True
        # "U87 and AKG C414": a brand/name word followed by a model
        if r.isalpha() and r.lower() not in _NOT_ITEM and len(rt) > 1 and _model_like(rt[1]):
            return True
    return False


def semicolon_lot(title):
    """True for a two-item lot sold as one ad with a semicolon between the items
    ("EL8 Distressor; Soyuz Lakeside"). The word before the ";" must look like a model and the
    word after must be a model or a Capitalised name that is not filler ("works", "Original box")."""
    t = (title or "").strip()
    if ";" not in t:
        return False
    parts = [p.strip() for p in t.split(";") if p.strip()]
    for left, right in zip(parts, parts[1:]):
        lt, rt = left.split(), right.split()
        if not lt or not rt or not any(_model_like(w) for w in lt[-2:]):
            continue
        r = _clean(rt[0])
        if _model_like(r):
            return True
        if len(r) >= 3 and r[0].isupper() and r.isalpha() and r.lower() not in _NOT_ITEM:
            return True
    return False


_BIG_LOT = re.compile(
    r"\b(?:(?:huge|big|large|job)\s+)?lots?\s+of\s+(\d{1,3})\b"
    r"|\b(\d{1,3})\s+(?:units|pieces|pcs|modules|items)\b"
    r"|\b(?:huge|big|large)\s+lot\b", re.I)


# "Amp with a pair of monitors", "Amp + pair of monitors": a joiner then a pair/set, mid-title.
# A pair/set of cables, knobs, tubes, headphones... is an extra with ONE item, not a second item.
_MID_PAIR = re.compile(
    r"\S.*(?:\b(?:with|w/|plus|and)|&|\+)\s+(?:a\s+|an\s+)?(?:pair|set)\s+of\b"
    r"(?!\s+(?:(?:new|nos|original|matched|spare|extra|replacement|brand\s+new)\s+)?"
    r"(?:cables?|cords?|leads?|knobs?|tubes?|valves?|headphones?|cards?|rack\s*ears?|ears?|rails?|"
    r"mounts?|stands?|feet|fuses?|batter(?:y|ies)|caps?|capacitors?|pads?|covers?|bags?|cases?|"
    r"handles?|screws?|bolts?|strings?|wheels?)\b)", re.I)

# "Monitor Pair + CLA-200 Amp": a pair/set, a + or &, then a model-ish token (letters+digits)
# or a gear word within the next 3 words. Accessory tails (case, stands, cables, box) don't match.
_PAIR_PLUS = re.compile(
    r"\b(?:pair|set)\s*(?:\+|&)\s*(?:[\w/.\"'-]+\s+){0,2}"
    r"(?:[A-Za-z]+-?\d[\w-]*|\d+-?[A-Za-z]+\d[\w-]*"
    r"|(?:amp|amplifier|mixer|interface|preamp|compressor|console)s?\b)", re.I)


def multi_item_lot(title):
    """True when the title says it is a lot of 3+ items ("Huge Lot Of 27 ... Modules",
    "12 units", "huge lot", "4 Earthworks DM20"). Used to keep lots out of single-item strips."""
    t = (title or "").strip()
    if not t:
        return False
    for m in _BIG_LOT.finditer(t):
        g = next((x for x in m.groups() if x), None)
        if g is None or int(g) >= 3:
            return True
    if _MID_PAIR.search(t) or _PAIR_PLUS.search(t) or semicolon_lot(t):
        return True
    n = quantity_count(t)
    return bool(n and n >= 3)
