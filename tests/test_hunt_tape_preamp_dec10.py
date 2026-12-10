"""Ampex 350/351 is also a famous tube mic preamp: preamp ads (and Warm Audio's "Ampex 351" style pre) and
bias modules must not land in the Hunt "Tape machines" lane; real machines that mention a preamp still do.
Run: python tests/test_hunt_tape_preamp_dec10.py (from the project folder)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import hunt_board as HB  # noqa: E402


def test_preamps_and_modules_are_not_machines():
    for t in ["Warm Audio WA-MPX Single-Channel Tube Microphone Preamp Mono Mic Pre Ampex 351",
              "Ampex 351 Tube Preamp Vintage Rare Modified Microphone Mic Pre",
              "Vintage Ampex 350 Tube Mic Preamp w/ Power Supply & Case",
              "Ampex 350 Microphone Peamp 1950's - Grey",
              "NEW OLD STOCK Ampex 4050433-08 MM-1200 MM-1100 MM-1000 AG-440 Bias Module"]:
        assert not HB.is_tape_machine(t), t


def test_real_machines_that_mention_a_preamp_stay():
    for t in ["Ampex 350 1/4 mono tape machine with preamp and PSU",
              "Ampex AG-350 reel to reel with extra preamps",
              "Otari MX-5050 4-Track Reel-to-Reel Transport Deck, No Preamp",
              "Ampex ATR-102 1/2 inch 2-track recorder"]:
        assert HB.is_tape_machine(t), t


def test_eq_lane_skips_borrowed_pultec_names():
    for t in ["Just listed, tegler creme compressor.  ssl / Pultec",
              "Pair Rare Western Electric 310A Tube Line Amplifiers EQL Father of Pultec EQP-1",
              "Lindell Audio PEX-500VIN Vintage 500-Series Pultec Equalizer",
              "IGS Audio Rubber Bands 500 ME Stereo Mastering Pultec EQ"]:
        assert not HB.is_outboard_eq(t), t
    assert HB.is_outboard_eq("Vintage Pultec EQP1A3 Equalizer")


if __name__ == "__main__":
    test_eq_lane_skips_borrowed_pultec_names()
    test_preamps_and_modules_are_not_machines()
    test_real_machines_that_mention_a_preamp_stay()
    print("ok")
