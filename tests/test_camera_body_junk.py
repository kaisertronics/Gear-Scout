"""Camera bodies sold with a small mic stay off Home/Mics; real studio mics stay."""
from scrapers.odd_gear import is_camera_aviation_gear


def test_camera_bodies_hidden():
    for t in ("Sony Alpha 7 IV Camera with Comica V30 Lite Microphone",
              "Canon EOS R6 mirrorless with Rode mic",
              "Sony A7III camera body + shotgun mic",
              "Video camera kit with microphone"):
        assert is_camera_aviation_gear({"title": t}), t


def test_studio_gear_kept():
    for t in ("Neumann U87 Ai Large Diaphragm Condenser Microphone",
              "Rode K2 Tube Condenser Microphone",
              "Universal Audio 610 Classic tube preamp",
              "AKG C414 XLS stereo pair", ""):
        assert not is_camera_aviation_gear({"title": t}), t


if __name__ == "__main__":
    test_camera_bodies_hidden()
    test_studio_gear_kept()
    print("ok")
