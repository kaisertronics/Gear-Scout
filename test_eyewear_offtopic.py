from scrapers.enrich import is_not_audio

BAD = [
    "Revo HUDDIE RE 1000 02 Polarized Sunglasses – Tortoise / Cream (54-19-133)",
    "Ray-Ban Eyewear frames",
    "Mens Wristwatch RE 1000",
    "Leather Handbag RE 1000",
    "Perfume 100ml",
    "Silver Necklace and Earrings set",
]
GOOD = [
    "Sennheiser HD 600 Headphones",
    "Shure SE215 in-ear monitors",
    "Neumann TLM 103 Condenser Mic",
    "Electro-Voice RE20 Microphone",
    "Polar pattern switchable condenser mic",
    "Apple AirPods earbuds",
    "Sony MDR-7506 earphones",
]
for t in BAD:
    assert is_not_audio(t), "should be not-audio: " + t
for t in GOOD:
    assert not is_not_audio(t), "should pass: " + t
print("OK")
