import unittest

from scrapers.enrich import dup_key
from scrapers.reposts import one_card_per_ad


def _key(l):
    return dup_key(l.get("title"), l.get("price")) or "u|" + str(l.get("url"))


class HotDedupeTest(unittest.TestCase):
    def test_hot_drops_ad_already_in_new_keeps_others(self):
        new = [{"title": "Dachman Audio DA-67", "price": "$900", "url": "https://reverb.com/item/103855584-dachman-audio-da-67"}]
        hot = [
            {"title": "Dachman Audio DA-67", "price": "$900", "url": "https://reverb.com/item/103855584-dachman-audio-da-67"},
            {"title": "Neve 1073 preamp", "price": "$1,500", "url": "https://reverb.com/item/1-neve-1073"},
        ]
        shown = {_key(l) for l in new}
        out = one_card_per_ad(hot, shown)
        self.assertEqual([l["title"] for l in out], ["Neve 1073 preamp"])


if __name__ == "__main__":
    unittest.main()
