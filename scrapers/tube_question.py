"""Tube-gear question drafter: one copy-ready question to ask the seller of a
tube (valve) microphone or tube preamp about tube age and last replacement.
Draft only: sends nothing anywhere, no network, no AI. Never raises; returns
None unless the listing looks like tube gear.
"""
import re
from typing import Optional

QUESTION = ("Hi, is the mic/unit still on its original tube? Do you know roughly "
            "how old the tube is, and when it was last replaced (and by whom)? "
            "Thanks!")

# Models and makers that are tubed (or are almost always tubed).
_MODELS = re.compile(
    r"\b(?:u\s?47|u\s?67|u\s?48|c\s?12|cv\s?12|ela\s?m\s?25[01]|m\s?49|m\s?269|"
    r"telefunken|soyuz|peluso|22\s?47|22\s?251|vanguard\s?v\d+|"
    r"ecc\s?8[1-3]|12a[xt]7|ecc\d+|e\.?a\.?r\.?\s?\d+|"
    r"sony\s?c[\s-]?800g|c[\s-]?800g|brauner\s?vm1|vm1)\b", re.I)
_TUBE_WORD = re.compile(r"\b(?:tube|tubes|valve|valves|tubed)\b", re.I)
_GEAR = re.compile(
    r"\b(?:mic|microphone|condenser|preamp|pre-amp|pre amp|channel strip|"
    r"mic pre|capsule)\b", re.I)
_SOLID = re.compile(r"\b(?:solid[\s-]?state|fet|tube[\s-]?less|no tube)\b", re.I)


def tube_question(title, description=None) -> Optional[str]:
    """Return the question to ask the seller, or None if not tube gear."""
    try:
        t = str(title or "")
        text = t + " " + str(description or "")
        if _MODELS.search(t):
            return QUESTION
        if _SOLID.search(text):
            return None
        if _MODELS.search(text) and _GEAR.search(text):
            return QUESTION
        if _TUBE_WORD.search(text) and _GEAR.search(text):
            return QUESTION
    except Exception:
        return None
    return None
