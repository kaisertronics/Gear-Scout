from scrapers.mixed_lot import quantity_count, lot_of_several

cases = [
    ("Golden Age Project Pre-73 MKIII Microphone Preamp (3-pack)", True, 3),
    ("Golden Age Project Pre-73 MKIII Microphone Preamp", False, None),
    ("Golden Age Pre-73 3 pack", True, 3),
    ("Golden Age Pre-73 3-pack", True, 3),
    ("Golden Age Pre-73 x3", True, 3),
    ("Golden Age Pre-73 set of 3", True, 3),
    ("Golden Age Pre-73 1-pack", False, None),
    ("Golden Age Pre-73 x1", False, None),
    ("Shure SM57 x 2.5mm cable", False, None),
    ("Shure SM57 x2.5mm", False, None),
    ("Golden Age Pre-73 25-pack", False, None),
    ("4 Earthworks DM20", True, 4),
    ("Allen & Heath", False, None),
]
for title, lot, qty in cases:
    assert lot_of_several(title) is lot, (title, lot_of_several(title))
    assert quantity_count(title) == qty, (title, quantity_count(title))
print("ok")
