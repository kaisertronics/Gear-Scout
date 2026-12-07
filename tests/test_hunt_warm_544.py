"""Item 544: the cache warm-up builds the /hunt list ahead, with the same cache name /hunt reads."""
import pathlib

SRC = (pathlib.Path(__file__).resolve().parent.parent / "dashboard.py").read_text()


def test_hunt_list_is_warmed():
    warm = SRC.split("def _keep_caches_warm", 1)[1]
    assert '_cached_find("hunt_board"' in warm
    assert '_cached_find("hunt_board"' in SRC.split("def hunt_page", 1)[1].split("def _fresh_unlisted", 1)[0]


if __name__ == "__main__":
    test_hunt_list_is_warmed()
    print("ok")
