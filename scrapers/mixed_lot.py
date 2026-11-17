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
