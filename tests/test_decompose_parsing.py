"""Model-side parsing of decompose answers (found on Qwen3.5-4B output, 19 Dec 2026)."""
from thirdangle.eval import diagnose

BOLT = diagnose.CHAINS["boltcircle"]
SCALE = diagnose.CHAINS["scale"]


def test_clock_positions_in_preamble_are_not_counts():
    resp = ("- Quadrant 1: 3 o'clock to 6 o'clock\n- Quadrant 2: 6 o'clock to 9 o'clock\n"
            "QUADRANT 1 (3 o'clock to 6 o'clock): 14\nQUADRANT 2 (6 o'clock to 9 o'clock): 15\n"
            "QUADRANT 3 (9 o'clock to 12 o'clock): 14\nQUADRANT 4 (12 o'clock to 3 o'clock): 15\n")
    assert diagnose.parse_model_steps(resp, BOLT) == {"q1": "14", "q2": "15", "q3": "14", "q4": "15"}


def test_free_form_counts_are_read():
    resp = "**Quadrant 1 (3 to 6):**\nVisually, there are 12 holes in this quadrant.\n\n**Quadrant 2 (6 to 9):**\nSame pattern — 12 holes.\n"
    assert diagnose.parse_model_steps(resp, BOLT) == {"q1": "12", "q2": "12"}


def test_running_enumeration_is_not_a_count():
    resp = "QUADRANT 1 (3 o'clock to 6 o'clock):**\n\nStarting at 3 o'clock:\n\n- At 3 o'clock: 1 hole\n- next\n"
    assert diagnose.parse_model_steps(resp, BOLT) == {}


def test_ratio_takes_the_ratio_not_the_fraction():
    assert diagnose.parse_model_steps("RATIO: 25/28 ≈ 0.89 times", SCALE) == {"ratio": "0.89"}
    assert diagnose.parse_model_steps("Let's compute the ratio: 25 mm\nRATIO: 1.04 times\nANSWER: D", SCALE) == {"ratio": "1.04"}
    assert diagnose.parse_model_steps("the ratio is about 3", SCALE) == {}
