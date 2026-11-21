"""Item 207: SSL/Shure/ATC cards dim unless 30%+ under used value."""
from scrapers.brand_dim import is_dimmed

sm7b = {"title": "Shure SM7B dynamic microphone", "price": "$400"}
assert is_dimmed(sm7b, used=400) is True, "full price Shure should dim"
assert is_dimmed({"title": "Shure SM7B", "price": "$240"}, used=400) is False, "40% under should not dim"
assert is_dimmed({"title": "Shure SM7B", "price": "$290"}, used=400) is True, "27% under is not enough"
assert is_dimmed({"title": "Neumann U87 Ai", "price": "$3000"}, used=3000) is False, "Neumann never dims"
assert is_dimmed({"title": "Neumann U87 Ai", "price": "$3000"}, used=None) is False
assert is_dimmed({"title": "ATC SCM20 pair", "price": "$1500"}, used=1500) is True
assert is_dimmed({"title": "Solid State Logic Sigma", "price": "$2000"}, used=2000) is True
assert is_dimmed({"title": "Ashure thing"}, used=100) is False
print("brand_dim 207 OK")
