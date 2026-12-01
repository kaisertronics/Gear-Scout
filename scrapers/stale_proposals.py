"""
Stale-proposal sweeper: finds ideas still marked "proposed" whose key words
already show up in a later What's-new entry, meaning they were probably built.
Reads stored data only; sends nothing; never changes proposals.
"""
import json
import re

GENERIC = {"home", "strip", "strips", "mics", "deals", "check", "page", "pages", "that", "with",
           "which", "their", "there", "about", "other", "after", "before", "from", "this", "these"}


def _words(text: str) -> set:
    return {w for w in re.findall(r"[a-z]{5,}", (text or "").lower()) if w not in GENERIC}


def report(changelog_path="static/changelog.json", proposals=None) -> list:
    try:
        if proposals is None:
            from scrapers import proposals as _p
            proposals = _p.load()
        with open(changelog_path) as f:
            log = json.load(f)
        entries = []
        for e in log:
            text = (e.get("title") or "") + " " + " ".join(str(i) for i in (e.get("items") or []))
            entries.append((str(e.get("date") or "")[:10], _words(text)))
        out = []
        for p in proposals:
            if p.get("status") != "proposed":
                continue
            words = _words(p.get("title", ""))
            if len(words) < 2:
                continue
            since = str(p.get("at") or "")[:10]
            need = 0.7 * len(words)
            for date, ew in entries:
                if date >= since and len(words & ew) >= need:
                    out.append({"id": p.get("id"), "title": p.get("title"), "why": p.get("why", "")})
                    break
        return out
    except Exception:
        return []
