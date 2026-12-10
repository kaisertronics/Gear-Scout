"""Local strip: a small "headphones" chip only when headphones are the only device named."""
from scrapers.enrich import headphones_chip


def test_headphones():
    assert headphones_chip("Sennheiser HD 620S headphones") == "headphones"
    assert headphones_chip("Beyerdynamic DT 770 Headphone") == "headphones"


def test_not_headphones():
    assert headphones_chip("Behringer HA400 headphone amp") is None
    assert headphones_chip("Shure SM7B mic with headphones") is None
    assert headphones_chip("Neve 1073 preamp") is None
    assert headphones_chip("") is None
    assert headphones_chip(None) is None


if __name__ == "__main__":
    test_headphones()
    test_not_headphones()
    print("ok")
