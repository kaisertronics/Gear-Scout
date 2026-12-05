"""Item 497: guitar/bass amp bundles stay off Home strips; studio amps and preamps stay."""
from scrapers.home_new_filter import is_guitar_amp_bundle


def test_guitar_amps_hidden():
    for t in ("Fender Acoustasonic amp bundle", "Fender Frontman 25R guitar amp",
              "Fender Rumble 100 bass amp", "Fender Champion 40", "Marshall combo amp",
              "Peavey practice amp", "Guitar amp + cable + gig bag"):
        assert is_guitar_amp_bundle(t), t


def test_studio_gear_kept():
    for t in ("Universal Audio 610 tube preamp", "Neve 1073 amp", "Mackie power amp",
              "Crown power amplifier", "Bass amp DI preamp Avalon U5", "Neumann U87 Ai",
              "Guitar amp reamp box with DI", "", None):
        assert not is_guitar_amp_bundle(t), t


if __name__ == "__main__":
    test_guitar_amps_hidden()
    test_studio_gear_kept()
    print("ok")
