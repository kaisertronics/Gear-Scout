"""Email cards show 'Cut twice' only for ads with 2+ price drops."""
import scrapers.emailer as emailer
import scrapers.store as store
from scrapers import mic_focus

sent = []
emailer.send_html_email = lambda html, subject, cfg: sent.append(html) or True
HIST = {
    "g2": [(1, 900), (2, 800), (3, 700)],
    "g1": [(1, 900), (2, 800)],
}
calls = []
store.price_history_for = lambda ids: calls.append(list(ids)) or {k: HIST[k] for k in ids if k in HIST}


def row(gid, n):
    return {"global_id": gid, "url": f"https://x.test/{n}", "title": f"Ad {n}",
            "mic": {"name": "Mic", "delivered": 700}, "source_name": "Test"}


cfg = {"email": {"from": "a@b.c", "password": "x"}}
assert mic_focus._email_hits(cfg, "t", [row("g2", "TWO"), row("g1", "ONE"), row(None, "NONE")])
html = sent[-1]
assert len(calls) == 1, calls
assert html.count("Cut twice") == 1, html.count("Cut twice")
assert html.index("Cut twice") < html.index("Ad ONE")
assert "Ad TWO" in html and "Ad ONE" in html and "Ad NONE" in html


def boom(ids):
    raise RuntimeError("db down")


store.price_history_for = boom
assert mic_focus._email_hits(cfg, "t", [row("g2", "TWO")])
assert "Cut twice" not in sent[-1]
print("OK")
