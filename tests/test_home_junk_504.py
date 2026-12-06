"""Cheap USB interfaces, guitar amps and USB controllers stay off Home; real studio gear stays."""
from scrapers.odd_gear import drop_odd_gear
from scrapers.home_new_filter import strip_filter


def _kept(t):
    """Real Home pipeline: the shared strip filter, then the odd-gear filter."""
    # 'new' folds studio monitors out by design (they live on the monitor strip), so a title
    # counts as kept if either strip shows it.
    for strip in ("new", "monitor_strip"):
        rows = strip_filter([{"title": t}], strip)
        if rows and drop_odd_gear(rows):
            return True
    return False


def test_junk_hidden():
    for t in ("Motu M2 USA interface",
              "Tascam interface  208i",
              "Audient iD2 10in | 6out Desktop Audio Interface",
              "Focusrite Scarlett 2i2 3rd Gen",
              "Focusrite Solo USB audio interface",
              "Behringer UMC202HD",
              "PreSonus AudioBox USB 96",
              "FENDER ACOUSTASONIC 15 AMP/ SHURE MICROPHONE W/ STAND/ LIKE NEW!",
              "Fender Champion 40 amp",
              "Yamaha CC1 USB Controller with Motorized Fader and Stream Deck"):
        assert not _kept(t), t


def test_studio_gear_kept():
    for t in ("Universal Audio Apollo Twin Silver(1st Generation) Thunderbolt Interface",
              "Universal Audio Apollo x8p Heritage Edition - Mint - 8 Unison Preamps",
              "Apogee Ensemble Thunderbolt interface",
              "RME Fireface UCX II",
              "Audient ASP880 8 channel preamp",
              "Preamp Universal Audio 610 Classic tube",
              "Empirical Labs EL8-X Distressor",
              "Genelec 8010A Active Studio Monitor (Single)",
              "Neumann U87 condenser Microphone",
              "Avalon 737sp microphone preamp"):
        assert _kept(t), t


if __name__ == "__main__":
    test_junk_hidden()
    test_studio_gear_kept()
    print("ok")
