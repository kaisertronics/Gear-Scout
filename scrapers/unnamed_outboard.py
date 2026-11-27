"""Guess what an unnamed rack preamp / compressor / EQ / channel strip might be.

Pure function, no I/O. identify() only answers for a generic outboard title
("vintage tube preamp", "rack compressor", "channel strip", "2 channel mic pre")
that names no brand or model. It then looks for clues in the title and
description ("500 series", "opto", "FET", "Neve style", "made in England") and
lists likely candidate families. Conservative: anything unclear means None, and
guesses are hints, never a claim.
"""
import re
from typing import Optional

MAX_GUESSES = 3

# Generic outboard wording the title must contain.
_KIND = re.compile(
    r"\b(?:pre[\s-]?amps?|mic[\s-]?pres?|mic\s+preamps?|compressors?|limiters?|eq|equali[sz]ers?|channel\s*strips?)\b", re.I)

# Any brand or model in the title (or a model-ish token) means it is not unnamed.
_BRANDS = re.compile(
    r"\b(aea|akg|api|neve|ssl|solid\s*state\s*logic|universal\s*audio|ua|urei|teletronix|la[\s-]?2a|la[\s-]?3a|1176|1073|1084|"
    r"distressor|empirical|manley|chandler|vintech|great\s*river|focusrite|avalon|dbx|tube[\s-]?tech|summit|pultec|retro|"
    r"warm\s*audio|drawmer|lexicon|tc\s*electronic|art|behringer|presonus|bae|rupert|elysia|millennia|grace|sontec|"
    r"fairchild|shadow\s*hills|tonelux|lindell|purple|black\s*lion|golden\s*age|klark|alesis|mackie|tascam|rolls|"
    r"smart\s*research|buzz|cranborne|rockruepel|heritage|jdk|daking|langevin|cad|audient|trident|amek|"
    r"rme|apogee|tl\s*audio|joemeek|joe\s*meek|symetrix|aphex|rane|ashly|peavey|samson|"
    r"[a-z]{1,4}-?\d{2,4}[a-z]?)\b", re.I)

_NOT_OUTBOARD = re.compile(
    r"\b(?:mics?|microphones?|cables?|cases?|bags?|stands?|parts?|for\s+parts|repair|broken|not\s+working|"
    r"lot|bundle|kit|mixers?|mixing|consoles?|interfaces?|speakers?|monitors?|headphones?|pedals?|guitar|bass|"
    r"amps?|amplifiers?|plugins?|software|manual|knobs?|faceplates?|rack\s*ears?|rails?)\b", re.I)

_MIC_PRE = re.compile(r"\bmic(?:rophone)?[\s-]?pre(?:amp)?s?\b", re.I)

# (clue regex, candidate families, clue text). Candidates are ordered, best first.
_CLUES = [
    (re.compile(r"\bneve[\s-]*(?:style|type|like|inspired|clone)\b|\b1073[\s-]*(?:style|type|like|inspired|clone)\b", re.I),
     ["Neve 1073 style clone", "Neve 1084 style clone"], "'Neve / 1073 style' wording"),
    (re.compile(r"\bapi[\s-]*(?:style|type|like|inspired|clone)\b|\b(?:312|512|550|560)[\s-]*(?:style|type|like|clone)\b", re.I),
     ["API 512 / 312 style clone", "API 550 / 560 EQ style"], "'API style' wording"),
    (re.compile(r"\bla[\s-]?2a[\s-]*(?:style|type|like|inspired|clone)\b", re.I),
     ["Teletronix LA-2A style clone"], "'LA-2A style' wording"),
    (re.compile(r"\b1176[\s-]*(?:style|type|like|inspired|clone)\b", re.I),
     ["UREI / Universal Audio 1176 style clone"], "'1176 style' wording"),
    (re.compile(r"\bpultec[\s-]*(?:style|type|like|inspired|clone)\b", re.I),
     ["Pultec EQP-1A style clone"], "'Pultec style' wording"),
    (re.compile(r"\b500[\s-]?series\b|\blunch\s?box\b|\bvpr\b", re.I),
     ["500-series module (API / Neve style)", "500-series clone module"], "500-series format"),
    (re.compile(r"\bvari[\s-]?mu\b|\bvariable[\s-]?mu\b", re.I),
     ["Manley Vari-Mu / Fairchild style", "Vari-mu tube compressor"], "variable-mu design"),
    (re.compile(r"\bopto\b|\boptical\b", re.I),
     ["LA-2A style opto compressor", "Tube-Tech CL 1B / Summit TLA-100 style"], "optical (opto) compressor"),
    (re.compile(r"\bfet\b", re.I),
     ["1176 style FET compressor", "Distressor / FET-type limiter"], "FET design"),
    (re.compile(r"\bdiscrete\b", re.I),
     ["API / Neve style discrete preamp", "Great River / Chandler style discrete"], "discrete circuitry"),
    (re.compile(r"\b(?:input\s+|output\s+)?transformers?\b", re.I),
     ["Transformer-coupled preamp (Neve / API / Vintech style)"], "transformer mentioned"),
    (re.compile(r"\bmade in (?:england|uk|britain|u\.k\.)\b|\bbritish\b", re.I),
     ["Neve / AMS / Focusrite Red era", "Calrec / Helios style"], "made in England"),
    (re.compile(r"\bmade in (?:the\s+)?(?:usa|u\.s\.a\.|united states)\b|\bamerican[\s-]made\b", re.I),
     ["API / UREI / Universal Audio era", "Manley / Great River / Chandler"], "made in USA"),
    (re.compile(r"\bmade in germany\b|\bgerman(?:y)?\b", re.I),
     ["Telefunken / Siemens / EMT era", "Lindell / Elysia style"], "made in Germany"),
    (re.compile(r"\btubes?\b|\bvalve\b|\b12a[xtu]7\b", re.I),
     ["Tube channel strip / preamp (Manley / Universal Audio style)", "Chinese tube preamp clone"], "tube design"),
]


def identify(title: Optional[str], description: Optional[str] = None) -> Optional[dict]:
    """{'guesses': [family, ...], 'reason': str} for a generic-titled outboard unit, else None."""
    if not title:
        return None
    t = title.strip()
    if not _KIND.search(t) or _BRANDS.search(t):
        return None
    # "mic pre" / "mic preamp" is the unit itself, not a microphone.
    if _NOT_OUTBOARD.search(_MIC_PRE.sub(" ", t)):
        return None
    text = f"{t} {description or ''}"
    guesses, why = [], []
    for rx, models, label in _CLUES:
        if rx.search(text):
            why.append(label)
            for m in models:
                if m not in guesses:
                    guesses.append(m)
    if not guesses:
        return None
    return {"guesses": guesses[:MAX_GUESSES], "reason": ", ".join(why[:3])}
