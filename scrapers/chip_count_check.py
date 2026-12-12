"""Read-only check: how many Home cards carry the "in your usual range" chip.
  docker exec gear-scout-dashboard python -m scrapers.chip_count_check"""
import re

CARD_RE = re.compile(r'class="listing-card[\s"]')
CHIP_RE = re.compile(r'>\s*in your usual range\s*</span>')


def count_chips(html: str) -> tuple:
    """Return (cards with the chip, total cards) for a page of HTML."""
    html = html or ""
    starts = [m.start() for m in CARD_RE.finditer(html)]
    chips = 0
    for i, s in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(html)
        if CHIP_RE.search(html, s, end):
            chips += 1
    return chips, len(starts)


def main() -> None:
    import dashboard
    client = dashboard.app.test_client()
    with client.session_transaction() as sess:
        sess["authenticated"] = True
    resp = client.get("/", headers={"X-GearScout-Test": "1"})
    chips, cards = count_chips(resp.get_data(as_text=True))
    print(f"chip count: {chips} of {cards} cards" + (" WARNING: zero" if chips == 0 and cards > 0 else ""))


if __name__ == "__main__":
    main()
