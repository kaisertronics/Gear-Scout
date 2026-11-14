import sys
sys.path.insert(0, '.')
from scrapers.odd_gear import is_big_console

for t in ("SSL C10HD Broadcast Console", "Calrec Q2 60 Analogue Audio Mixing Console"):
    assert is_big_console({"title": t}) is True, t
for t in ("Neve 1073 preamp", "SSL Bus Compressor G Series", "Mackie 1202VLZ4 mixer", "AKG C414 XLS",
          "Neve 1073 500 series module", "SSL XLogic channel strip", "SSL Fusion", "SSL SiX mixer"):
    assert is_big_console({"title": t}) is False, t
print("ok")
