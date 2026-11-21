import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.mixed_lot import lot_of_several

YES = ["4 Earthworks DM20", "Set of 3 Neumann U87", "2x Neve 1073", "2 Shure SM57 mics", "4 SM57"]
NO = ["Earthworks DM20", "2 Channel Preamp", "1176 Compressor", "4000 Series Console", "2 channel preamp Neve 1073",
      "Neve 1073 pair", "2020 Neumann U87", "1 Neumann U87", "Neumann U87 Vintage", "8 Channel API 512c", "2 Rack Space Case"]
for t in YES:
    assert lot_of_several(t), "should tag: " + t
for t in NO:
    assert not lot_of_several(t), "should NOT tag: " + t
print("OK")
