from scrapers.tube_question import tube_question

assert tube_question("Peluso 22 47 tube condenser mic", "") is not None
assert tube_question("Telefunken ELA M 251", None) is not None
assert tube_question("Neumann U87 Ai", "great shape") is None
assert tube_question("XLR cable", "10 ft") is None
assert tube_question("Neumann KM84", "") is None
assert tube_question("Cool Audio mic", "uses a valve, vintage") is not None
assert tube_question(None, None) is None
print("ok")
