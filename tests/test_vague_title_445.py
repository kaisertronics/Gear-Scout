import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.vague_title import vague_title

VAGUE = ["DBX EQ's", "Neve preamp", "Neumann microphone", "Universal Audio compressor"]
SPECIFIC = ["Neumann U87 Ai", "Neve 1073 preamp", "DBX 160A compressor", "Shure SM7B",
            "Audio interface", "Vintage preamp"]


def run():
    bad = []
    for t in VAGUE:
        if not vague_title(t):
            bad.append(("expected vague", t))
    for t in SPECIFIC:
        if vague_title(t):
            bad.append(("expected specific", t))
    if vague_title("Neve preamp", has_comp=True):
        bad.append(("comp present", "Neve preamp"))
    if vague_title(None) or vague_title(""):
        bad.append(("empty", ""))
    return bad


if __name__ == "__main__":
    b = run()
    print("FAIL" if b else "OK", b)
    sys.exit(1 if b else 0)
