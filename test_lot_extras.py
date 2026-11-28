from scrapers.mixed_lot import multi_item_lot


def main():
    # One item that comes with spare parts is not a lot.
    for t in ["Neve 1073 preamp with a set of new knobs", "Warm Audio WA-87 and pair of cables",
              "Universal Audio 1176 with a set of tubes", "Shure SM7B w/ a pair of headphones"]:
        assert not multi_item_lot(t), t
    # Two real items still are.
    for t in ["Amp with a pair of monitors", "Amp + pair of Yamaha HS8 monitors", "Huge Lot Of 27 API Modules"]:
        assert multi_item_lot(t), t
    print("ok")


main()
