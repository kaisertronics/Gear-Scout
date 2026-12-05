"""Item 504: cheap consumer interfaces and amp-led bundles stay off Home; real studio gear stays."""
from scrapers.home_new_filter import is_amp_led_bundle, is_entry_interface, strip_filter

JUNK = ("Motu M2 USA interface",
        "FENDER ACOUSTASONIC 15 AMP/ SHURE MICROPHONE W/ STAND/ LIKE NEW!",
        "Focusrite Scarlett Solo 3rd Gen", "Focusrite Scarlett 2i2",
        "Behringer UMC202HD", "Behringer U-Phoria UM2", "PreSonus AudioBox USB 96",
        "Steinberg UR22 MkII", "Tascam US-2x2")
REAL = ("Universal Audio Apollo Twin Silver(1st Generation) Thunderbolt Interface",
        "Universal Audio Apollo x8p Heritage Edition - Mint - 8 Unison Preamps",
        "Neumann U87 condenser Microphone + Avalon 737sp microphone preamp bundle",
        "API 512c mic preamp", "Audient iD2 10in | 6out Desktop Audio Interface",
        "Genelec 8010A Active Studio Monitor (Single)", "Shure SM7B microphone",
        "Apogee Duet 3 interface", "RME Babyface Pro FS", "Mackie power amp")


def _junk(t):
    return is_amp_led_bundle(t) or is_entry_interface(t)


def test_junk_titles_flagged():
    for t in JUNK:
        assert _junk(t), t


def test_real_gear_kept():
    for t in REAL:
        assert not _junk(t), t


def test_strip_filter_drops_junk_even_with_mic_tag():
    rows = [{"title": t, "price": 150, "mic": {"pct": 0} if "microphone" in t.lower() else None} for t in JUNK + REAL]
    kept = {r["title"] for r in strip_filter(rows, "new")}
    for t in JUNK:
        assert t not in kept, t


def test_starred_junk_stays():
    rows = [{"title": "Motu M2 USA interface", "price": 150, "favorite": True}]
    assert len(strip_filter(rows, "new")) == 1


if __name__ == "__main__":
    test_junk_titles_flagged()
    test_real_gear_kept()
    test_strip_filter_drops_junk_even_with_mic_tag()
    test_starred_junk_stays()
    print("ok")
