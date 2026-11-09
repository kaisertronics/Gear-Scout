"""'Test in person' checklist for local pickups (show-time only, pure, never raises).

checklist_for(title) -> {"kind": ..., "items": [...]} or None for cables, accessories
and anything that is not one of the gear types below.
"""
import re

PUBLIC_LINE = "Meet in a public place; bring your own XLR cable and headphones."

_ACCESSORY = re.compile(
    r"\b(cable|cables|cord|patch ?bay|snake|stand|boom|shock ?mount|pop ?filter|windscreen|"
    r"case|bag|cover|adapter|clip|holder|mount|rack ?(?:ears|shelf)|power supply only|"
    r"psu only|capsule only|replacement|tube set|tubes? only|manual|box only|poster|sticker)\b", re.I)
_NOT_STUDIO = re.compile(
    r"\b(guitar|bass|pedal|stompbox|amp|amplifier|combo|cab|cabinet|drum|snare|keyboard|synth|"
    r"synthesizer|speaker|monitor|monitors|turntable|headphones?|violin|trumpet|saxophone)\b", re.I)

_RIBBON = re.compile(r"\bribbon\b|\br-?(?:84|121|122)\b|\broyer\b|\bcoles\b|\b4038\b|\bbeyer m160\b|\bm160\b|\bmd ?441\b", re.I)
_MIC_WORD = re.compile(r"\bmic(?:rophone)?s?\b|\bcondenser\b|\blarge[\s-]?diaphragm\b|\bldc\b|\bu ?47\b|\bu ?87\b|\bc12\b|\bak?g c ?\d", re.I)
_TUBE = re.compile(r"\btube\b|\bvalve\b|\bu ?47\b|\bc12\b|\bm ?149\b|\b251\b|\belam\b|\bt-?47\b|\bat-?4060\b|\bat-?5047\b", re.I)
_LDC = re.compile(r"\blarge[\s-]?diaphragm\b|\bldc\b|\bu ?87\b|\bu ?47\b|\bc12\b|\bc414\b|\bak?g c ?(?:414|12|24)\b|\btlm ?\d+\b|\bcondenser\b", re.I)
_PREAMP = re.compile(r"\bpre-?amps?\b|\bmic pre\b|\bneve 10(?:73|66|84)\b|\b1073\b|\bapi ?512\b|\bgraham patten\b|\bgap ?73\b|\bgrace m10[1-8]\b|\bfmr ?rnp\b|\bgolden age pre\b|\bavalon\b", re.I)
_COMP = re.compile(r"\bcompressors?\b|\blimiter\b|\b1176\b|\bla-?2a\b|\bla-?3a\b|\bdistressor\b|\bdbx ?160\b|\bapi ?2500\b|\bapi ?525\b|\bdiode bridge\b|\bfairchild\b|\bpultec\b(?=.*comp)", re.I)
_EQ = re.compile(r"\beqs?\b|\bequali[sz]er\b|\bpultec\b|\bpeq-?\d*\b|\bapi ?550\b|\bapi ?560\b|\bmaag\b|\bneve 1081\b|\b1081\b", re.I)
_INTERFACE = re.compile(r"\binterface\b|\bapollo\b|\bapogee\b|\bduet\b|\bsymphony\b|\bquartet\b|\bubox\b|\bscarlett\b|\bclarett\b|\bmotu\b|\bm4\b|\bultralite\b|\b828\b|\bconverters?\b|\badat\b|\bad/?da\b|\bfireface\b|\brme\b|\bprism sound\b|\blynx\b|\bantelope\b|\bsolid state logic ssl 2\b|\bssl ?2\+?\b|\bumc\b|\bpresonus (?:studio|audiobox)\b|\bapollo twin\b|\bapollo x\d?\b|\bavid mbox\b|\bmbox\b", re.I)

_TUBE_ITEMS = [
    "Power it up and leave it on for 15 minutes.",
    "Listen for hum, crackle or hiss with nothing plugged in or playing.",
    "Look at the capsule (the round mesh head) for dents, dust or fingerprints.",
    "Confirm the original power supply and cable come with it.",
    "On a multi-pattern mic, try every pattern and check each sounds the same level.",
]
_RIBBON_ITEMS = [
    "Never send phantom power (48V) to a ribbon mic unless it is rated for it; turn it off first.",
    "Hold it up to a light and look through the grille: the ribbon should be straight, not sagging or kinked.",
    "Never blow into it or drop it; ribbons are fragile.",
    "Speak or tap near it and listen for a thin, noisy or distorted sound.",
    "Check the grille for dents and the connector for looseness.",
]
_LDC_ITEMS = [
    "Check the capsule (the round mesh head) for dents, dust or fingerprints.",
    "Plug it in with phantom power on and listen for hiss or crackle with no one talking.",
    "Tap the grille lightly and listen for rattles or loose parts.",
    "On a multi-pattern mic, try every pattern and check each sounds the same level.",
    "Confirm the shock mount and case come with it if the ad says so.",
]
_PREAMP_ITEMS = [
    "Turn the gain knob slowly through its whole range and listen for crackle.",
    "Test phantom power with a condenser mic, and check the switch clicks cleanly.",
    "Try every input (mic, line, instrument) and every channel.",
    "Check the level lights or meter respond when you talk.",
    "Wiggle the cables at the back and listen for dropouts.",
]
_COMP_ITEMS = [
    "Watch the meter: it should move smoothly as you send a loud signal in.",
    "Click through every ratio and attack/release switch; each should feel solid and sound clean.",
    "Turn each knob slowly and listen for crackle or sudden jumps.",
    "Bypass it and switch it back on; the sound should change, not drop out.",
    "Check both channels (or both outputs) if it is a stereo unit.",
]
_EQ_ITEMS = [
    "Sweep every boost and cut knob slowly and listen for crackle.",
    "Click through every frequency switch; none should skip or stick.",
    "Flip the EQ in and out; the level should stay about the same when flat.",
    "Check both channels sound the same with the knobs matched.",
    "Look for hum or buzz with nothing playing.",
]
_INTERFACE_ITEMS = [
    "Test every input and output you plan to use, including headphones.",
    "Plug it into your own computer and check it is recognised (USB, Thunderbolt or whatever it uses).",
    "Bring a laptop with your recording software and record a few seconds.",
    "Check the preamp gain knobs for crackle and that phantom power works.",
    "Ask which driver or software version it needs and whether it is still supported.",
]


def _has(rx, t):
    return bool(rx.search(t))


def checklist_for(title):
    """Return {"kind", "items"} for tube/ribbon/large-diaphragm mics, preamps,
    compressors, EQs and interfaces/converters; None for everything else."""
    try:
        t = (title or "").strip() if isinstance(title, str) else ""
        if not t:
            return None
        if _ACCESSORY.search(t) and not re.search(r"\b(?:with|w/|incl|includes|including)\b", t, re.I):
            # cables, stands, cases etc. (even if they name a mic) get nothing
            return None
        if _NOT_STUDIO.search(t) and not _has(_MIC_WORD, t):
            return None
        kind, items = None, None
        is_mic = _has(_MIC_WORD, t) or _has(_RIBBON, t)
        if _has(_RIBBON, t) and (is_mic or _has(_RIBBON, t)):
            kind, items = "ribbon mic", _RIBBON_ITEMS
        elif is_mic and _has(_TUBE, t):
            kind, items = "tube mic", _TUBE_ITEMS
        elif _has(_PREAMP, t) and not _has(_INTERFACE, t) and not _has(_COMP, t):
            kind, items = "mic preamp", _PREAMP_ITEMS
        elif _has(_COMP, t):
            kind, items = "compressor", _COMP_ITEMS
        elif _has(_EQ, t):
            kind, items = "EQ", _EQ_ITEMS
        elif _has(_INTERFACE, t):
            kind, items = "audio interface", _INTERFACE_ITEMS
        elif _has(_PREAMP, t):
            kind, items = "mic preamp", _PREAMP_ITEMS
        elif is_mic and _has(_LDC, t):
            kind, items = "large-diaphragm condenser", _LDC_ITEMS
        if not kind:
            return None
        return {"kind": kind, "items": list(items), "public": PUBLIC_LINE}
    except Exception:
        return None
