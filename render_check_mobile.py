"""Mobile layout check: loads every page in a real Chromium at phone sizes,
saves a screenshot and reports horizontal overflow, wide elements, tiny tap
targets and tiny text.

Run inside the dashboard container (that's where Chromium lives):
  docker exec gear-scout-dashboard python /config/render_check_mobile.py LABEL [--css-from-disk] [page ...]
Screenshots go to docs/mobile_pass/LABEL/. Pages are visited with the
X-GearScout-Test header so they are not counted as visits.
"""
import json
import sys
import time
from pathlib import Path

BASE = "http://localhost:8420"
OUT_ROOT = Path("/config/docs/mobile_pass")
PAGES = [
    "/", "/?inbox=1", "/mics", "/deals", "/steals", "/outboard", "/telex", "/wanted", "/lowest",
    "/starred-new", "/favorites", "/second-chance", "/shopping", "/health", "/search?q=neve",
    "/sources", "/settings", "/offers", "/overseas", "/sellers", "/flips", "/saved", "/sweetwater",
    "/fb-posts", "/ask", "/learning", "/whats-new", "/meetup", "/funding", "/insurance",
    "/dashboard", "/model", "/compare", "/offer", "/mics/built", "/builder", "/login",
]
SIZES = [("390x844", 390, 844), ("360x740", 360, 740)]

JS = r"""
() => {
  const vw = window.innerWidth;
  const out = {scrollW: document.documentElement.scrollWidth, vw, wide: [], tap: 0, tapEx: [], small: 0, smallEx: []};
  const desc = e => (e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).slice(0,2).join('.') : ''));
  const inScroller = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden') return true; } return false; };
  for (const e of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = e.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (r.right > vw + 1 && !inScroller(e) && cs.position !== 'fixed') {
      if (out.wide.length < 6) out.wide.push(desc(e) + ' right=' + Math.round(r.right));
    }
    if (e.matches('a[href],button,select,input:not([type=hidden]),summary')) {
      if (r.height < 40 && r.width < 400 && cs.display !== 'inline') { out.tap++; if (out.tapEx.length < 4) out.tapEx.push(desc(e) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); }
    }
    if (e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) {
      if (parseFloat(cs.fontSize) < 13) { out.small++; if (out.smallEx.length < 3) out.smallEx.push(desc(e) + ' ' + cs.fontSize); }
    }
  }
  return out;
}
"""


def main():
    from playwright.sync_api import sync_playwright
    args = sys.argv[1:]
    label = args.pop(0) if args else "run"
    css_disk = "--css-from-disk" in args
    args = [a for a in args if not a.startswith("--")]
    pages = args or PAGES
    out_dir = OUT_ROOT / label
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, w, h in SIZES:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True,
                                has_touch=True, extra_http_headers={"X-GearScout-Test": "1"},
                                user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1")
            if css_disk:
                css = Path("/config/static/style.css").read_text()
                ctx.route("**/static/style.css*", lambda r: r.fulfill(body=css, content_type="text/css"))
            for path in pages:
                pg = ctx.new_page()
                t = time.time()
                try:
                    pg.goto(BASE + path, wait_until="load", timeout=240000)
                    pg.wait_for_timeout(1500)
                    info = pg.evaluate(JS)
                    info["overflow"] = max(0, info["scrollW"] - info["vw"])
                    slug = (path.strip("/").replace("/", "_").replace("?", "_").replace("=", "-") or "home")
                    pg.screenshot(path=str(out_dir / f"{slug}_{name}.png"), full_page=False)
                    info["secs"] = round(time.time() - t, 1)
                except Exception as e:
                    info = {"error": str(e)[:120], "overflow": -1}
                results[f"{path} @{name}"] = info
                bad = info.get("overflow", 0) > 0 or info.get("wide")
                print(("OVER " if bad else "ok   ") + f"{path:22} {name} overflow={info.get('overflow')} "
                      f"tap<40={info.get('tap')} small={info.get('small')} {info.get('secs','')}s "
                      f"{info.get('wide') or ''} {info.get('error','')}", flush=True)
                pg.close()
            ctx.close()
        b.close()
    (out_dir / "results.json").write_text(json.dumps(results, indent=1))
    over = [k for k, v in results.items() if v.get("overflow", 0) > 0]
    print("PAGES WITH HORIZONTAL OVERFLOW:", len(over), over)


if __name__ == "__main__":
    main()
