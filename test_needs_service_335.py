"""Item 335: 'needs to be serviced' style titles count as needs-repair; 'recently serviced' etc. do not."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.enrich import needs_repair

FLAGGED = [
    "Avalon VT-737 preamp (needs to be serviced)",
    "Neve 1073 needs servicing",
    "LA-2A needs service",
    "Distressor needs a service",
    "Pultec in need of service",
    "API 512c in need of repair",
    "Telefunken needs recap",
    "Mic needs to be recapped",
]
NOT_FLAGGED = [
    "Avalon VT-737 recently serviced",
    "Neve 1073 just serviced",
    "LA-2A serviced by Tab-Funken",
    "1176 with service history",
    "Distressor no service needed",
    "Avalon VT-737 preamp",
]

bad = [t for t in FLAGGED if not needs_repair(t)] + [t for t in NOT_FLAGGED if needs_repair(t)]
for t in bad:
    print("WRONG:", t)

if bad:
    print("FAIL")
    sys.exit(1)
print("OK: all", len(FLAGGED) + len(NOT_FLAGGED), "phrases behave")
