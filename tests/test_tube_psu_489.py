from scrapers.tube_psu import tube_psu_note, CHIP


def test_tube_mic_no_psu_shows_chip():
    assert tube_psu_note("Vanguard V13 tube condenser mic") == CHIP
    assert tube_psu_note("SE Gemini II condenser microphone") == CHIP


def test_psu_mentioned_hides_chip():
    assert tube_psu_note("SE Gemini II with power supply and cable") == ""
    assert tube_psu_note("Vanguard V13 tube mic", "comes with PSU") == ""


def test_non_tube_mic_hides_chip():
    assert tube_psu_note("Shure SM7B dynamic mic") == ""
    assert tube_psu_note("") == ""
