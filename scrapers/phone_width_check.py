"""Read-only report for /health: "Phone-width page check". Renders each main page once (GET only, with
the test header so it is not counted as a visit) and flags a page when its HTML has no viewport meta tag
or uses inline fixed widths over 400px (width / min-width in a style attribute; max-width is ignored).
Results are kept ~24h in a small /data JSON file, so /health never renders pages on each open. Nothing
is written except that cache file; nothing is sent, hidden or changed."""
import json
import logging
import os
import re

CACHE_PATH = "/data/phone_width_check.json"
CACHE_SECS = 24 * 3600
PAGES = ["/", "/mics", "/deals", "/steals","/telex", "/starred-new", "/offers"]
LIMIT_PX = 400

_VIEWPORT = re.compile(r"<meta[^>]+name\s*=\s*[\"']viewport[\"']", re.I)
_STYLE = re.compile(r"style\s*=\s*\"([^\"]*)\"|style\s*=\s*'([^']*)'", re.I)
_WIDTH = re.compile(r"(?<![-\w])(min-width|width)\s*:\s*(\d+(?:\.\d+)?)px", re.I)


def check_html(html):
    """Returns {"viewport": bool, "wide": [str, ...]} for one page's HTML. Never raises."""
    html = html if isinstance(html, str) else ""
    wide = []
    for m in _STYLE.finditer(html):
        style = m.group(1) if m.group(1) is not None else (m.group(2) or "")
        for w in _WIDTH.finditer(style):
            try:
                if float(w.group(2)) > LIMIT_PX:
                    wide.append("%s:%spx" % (w.group(1).lower(), w.group(2)))
            except ValueError:
                pass
    return {"viewport": bool(_VIEWPORT.search(html)), "wide": sorted(set(wide))}


def scan(pages=None, client=None):
    """Render each page with the Flask test client (GET only). Returns a list of
    {"page","status","viewport","wide","flag"}; a page that is not found or errors is listed with
    flag False and its status so it is visible but not called a problem."""
    pages = PAGES if pages is None else pages
    if client is None:
        import dashboard
        client = dashboard.app.test_client()
    out = []
    for p in pages:
        if p == "/health":
            continue
        row = {"page": p, "status": 0, "viewport": True, "wide": [], "flag": False}
        try:
            with client.session_transaction() as s:
                s["authenticated"] = True
            r = client.get(p, headers={"X-GearScout-Test": "1"})
            row["status"] = r.status_code
            if r.status_code == 200:
                res = check_html(r.get_data(as_text=True))
                row.update(res)
                row["flag"] = (not res["viewport"]) or bool(res["wide"])
        except Exception:
            logging.getLogger(__name__).debug("phone_width scan %s failed", p, exc_info=True)
            row["status"] = -1
        out.append(row)
    return out


def _load(path=None):
    import time
    try:
        with open(path or CACHE_PATH) as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("rows"), list):
            return d, time.time() - float(d.get("at", 0))
    except Exception:
        pass
    return None, None


def report(cfg=None, path=None, scanner=None):
    """Used inside bg_cache (a background thread). Returns the saved rows if under 24h old,
    otherwise re-scans and saves. Returns [] if nothing could be checked."""
    import time
    d, age = _load(path)
    if d is not None and age is not None and age < CACHE_SECS:
        return d["rows"]
    rows = (scanner or scan)()
    try:
        p = path or CACHE_PATH
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            json.dump({"at": time.time(), "rows": rows}, f)
    except Exception:
        logging.getLogger(__name__).debug("phone_width save failed", exc_info=True)
    return rows
