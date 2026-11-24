"""Card shows 'Usually sells within a day' when median sell time < 1 day (item 240)."""
from jinja2 import Environment, FileSystemLoader

src = open("templates/_listing_card.html").read()
assert "Usually sells within a day" in src
assert "l.sale.days < 1" in src
env = Environment(loader=FileSystemLoader("templates"))
env.parse(src)  # template still parses
print("ok")
