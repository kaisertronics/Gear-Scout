"""Email cards show 'room to offer' only for old ads whose price never moved."""
import scrapers.emailer as emailer
import scrapers.store as store
from scrapers import mic_focus

sent = []
emailer.send_html_email = lambda html, subject, cfg: sent.append(html) or True
HIST = {
    "old": [("a", 900), ("b", 900)],
    "cut": [("a", 900), ("b", 800)],
    "new": [("a", 900)],
}
store.price_history_for = lambda ids: {k: HIST[k] for k in ids if k in HIST}


def row(gid, n, first):
    return {"global_id": gid, "url": f"https://x.test/{n}", "title": f"Ad {n}", "first_seen": first,
            "mic": {"name": "Mic", "delivered": 700}, "source_name": "Test"}


cfg = {"email": {"from": "a@b.c", "password": "x"}}
rows = [row("old", "OLD", "2020-01-01T00:00:00+00:00"), row("cut", "CUT", "2020-01-01T00:00:00+00:00"),
        row("new", "NEW", "2999-01-01T00:00:00+00:00"), row(None, "NONE", None)]
assert mic_focus._email_hits(cfg, "t", rows)
html = sent[-1]
assert html.count("room to offer") == 1, html.count("room to offer")
assert html.index("room to offer") < html.index("Ad CUT")


def boom(ids):
    raise RuntimeError("db down")


store.price_history_for = boom
assert mic_focus._email_hits(cfg, "t", rows[:1])
assert "room to offer" not in sent[-1]
print("OK")
