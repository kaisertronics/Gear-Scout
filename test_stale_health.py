from scrapers import freshness_check as FC
import dashboard

two = {"total": 12, "rows": [
    {"url": "http://example.com/a", "title": "Zzz Test Mic A", "reason": "sold or pending"},
    {"url": "http://example.com/b", "title": "Zzz Test Preamp B", "reason": "posted too long ago"},
]}
empty = {"total": 0, "rows": []}


def get_health(rep):
    FC.report = lambda: rep
    from scrapers import bg_cache
    bg_cache._state.pop("stale_report", None)
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    hdr = {"X-GearScout-Test": "1"}
    c.get("/health", headers=hdr)      # first view starts the background build
    bg_cache.wait_idle()
    r = c.get("/health", headers=hdr)  # second view shows it
    return r.status_code, r.get_data(as_text=True)


code, html = get_health(two)
assert code == 200, code
print("panel present:", "Stale ads caught on Home" in html, "| rows shown:", "Zzz Test Mic A" in html)
assert "Stale ads caught on Home" in html

code, html = get_health(empty)
assert code == 200, code
assert "Stale ads caught on Home" in html
assert "None flagged: every ad on Home passes the freshness check." in html
print("ok")
