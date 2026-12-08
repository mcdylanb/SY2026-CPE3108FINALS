"""Calculation steps tests (#6), all through the single core.estimate(...) seam.

Steps use x = minutes since midnight, outputs in the Dataset's unit, 4 significant
figures, and a typographic minus (U+2212) for negative numbers.
"""

import unittest

from solar_estimator.core import estimate
from solar_estimator.steps import sig4

MINUS = "−"


def text(result):
    return "\n".join(result.steps)


class Sig4Test(unittest.TestCase):
    def test_four_significant_figures(self):
        self.assertEqual(sig4(742.5), "742.5")
        self.assertEqual(sig4(100 + 100 / 3), "133.3")
        self.assertEqual(sig4(1 / 3), "0.3333")
        self.assertEqual(sig4(12346), "12350")
        self.assertEqual(sig4(0), "0")
        self.assertEqual(sig4(-0.0625), MINUS + "0.0625")


class LinearStepsTest(unittest.TestCase):
    def test_linear_steps_show_readings_formula_substitution_and_result(self):
        # 10:00 = 600 min -> 700 W, 11:00 = 660 min -> 785 W, Target 10:30 = 630 min
        # y = 700 + (785 - 700)(630 - 600)/(660 - 600) = 742.5 W
        result = estimate([("10:00", 700), ("11:00", 785)], "10:30")
        steps = result.steps
        self.assertIn("Target Time: 10:30 → x = 630 min since midnight", steps)
        self.assertIn("  (x_0, y_0) = (600, 700 W)   [10:00]", steps)
        self.assertIn("  (x_1, y_1) = (660, 785 W)   [11:00]", steps)
        self.assertIn("y = y_0 + (y_1 − y_0)·(x − x_0)/(x_1 − x_0)", steps)
        self.assertIn("y = 700 + (785 − 700)·(630 − 600)/(660 − 600)", steps)
        self.assertIn("y = 742.5 W", steps)
        self.assertEqual(steps[-1], "Estimate: 742.5 W at 10:30")

    def test_linear_steps_round_to_four_significant_figures(self):
        result = estimate([("09:00", 100), ("09:03", 200)], "09:01")
        self.assertIn("y = 133.3 W", result.steps)


class LagrangeStepsTest(unittest.TestCase):
    def setUp(self):
        # Hand computation in test_lagrange.py: L = -0.125, 0.75, 0.375; P = 725 W
        self.result = estimate(
            [("08:00", 200), ("10:00", 600), ("12:00", 800)], "11:00",
            method="lagrange", points=3,
        )

    def test_one_basis_line_per_reading_used(self):
        basis_lines = [line for line in self.result.steps if line.startswith("L_") and "(660)" in line]
        self.assertEqual(len(basis_lines), len(self.result.readings_used))
        self.assertEqual(
            basis_lines[0],
            f"L_0(660) = (660 − 600)/(480 − 600) · (660 − 720)/(480 − 720) = {MINUS}0.125",
        )
        self.assertTrue(basis_lines[1].endswith("= 0.75"))
        self.assertTrue(basis_lines[2].endswith("= 0.375"))

    def test_weighted_terms_and_sum(self):
        steps = self.result.steps
        self.assertIn(f"  y_0·L_0 = 200 · ({MINUS}0.125) = {MINUS}25 W", steps)
        self.assertIn("  y_1·L_1 = 600 · 0.75 = 450 W", steps)
        self.assertIn("  y_2·L_2 = 800 · 0.375 = 300 W", steps)
        self.assertIn(f"P(x) = Σ y_i·L_i(x) = ({MINUS}25) + 450 + 300 = 725 W", steps)
        self.assertEqual(steps[-1], "Estimate: 725 W at 11:00")

    def test_sum_equals_estimate_to_four_significant_figures(self):
        # A non-round case: 6 Readings, Target 10:20.
        day = [("06:00", 0), ("08:00", 400), ("10:00", 700), ("12:00", 800),
               ("14:00", 600), ("16:00", 100)]
        for points in (2, 3, 4, 5, 6):
            result = estimate(day, "10:20", method="lagrange", points=points)
            sum_line = next(line for line in result.steps if line.startswith("P(x) ="))
            self.assertTrue(
                sum_line.endswith(f"= {sig4(result.raw_estimate)} W"), (points, sum_line)
            )
            self.assertEqual(result.steps[-1], f"Estimate: {sig4(result.estimate)} W at 10:20")

    def test_clamp_note_when_raw_value_is_negative(self):
        # Cubic through 06:00 100 W, 07:00 0, 08:00 0, 09:00 1000 W dips below 0 at 07:30:
        # raw = -68.75 W, clamped to 0 W.
        result = estimate(
            [("06:00", 100), ("07:00", 0), ("08:00", 0), ("09:00", 1000)], "07:30",
            method="lagrange", points="all",
        )
        self.assertAlmostEqual(result.raw_estimate, -68.75)
        self.assertIn(f"= {MINUS}68.75 W", result.steps[-3])
        self.assertEqual(
            result.steps[-2],
            f"Raw value {MINUS}68.75 W is negative; a panel can't produce negative power, "
            "so the Estimate is clamped to 0 W.",
        )
        self.assertEqual(result.steps[-1], "Estimate: 0 W at 07:30")


class OtherStepsTest(unittest.TestCase):
    def test_exact_match_is_one_line(self):
        result = estimate([("10:00", 700), ("11:00", 785)], "11:00", method="lagrange")
        self.assertTrue(result.exact_match)
        self.assertEqual(
            result.steps,
            ["Target Time 11:00 (x = 660) matches a Reading exactly, so its output 785 W "
             "is returned directly (no interpolation)."],
        )

    def test_kw_dataset_shows_kw(self):
        result = estimate(
            [("08:00", 0.2), ("10:00", 0.6), ("12:00", 0.8)], "11:00",
            method="lagrange", points=3, unit="kW",
        )
        self.assertIn("  (x_0, y_0) = (480, 0.2 kW)   [08:00]", result.steps)
        self.assertIn(f"P(x) = Σ y_i·L_i(x) = ({MINUS}0.025) + 0.45 + 0.3 = 0.725 kW", result.steps)
        self.assertEqual(result.steps[-1], "Estimate: 0.725 kW at 11:00")
        self.assertNotIn(" W", text(result).replace(" kW", ""))

        linear = estimate([("10:00", 0.7), ("11:00", 0.785)], "10:30", unit="kW")
        self.assertIn("y = 0.7425 kW", linear.steps)

    def test_refusal_has_no_steps(self):
        self.assertEqual(estimate([("09:00", 500), ("11:00", 900)], "07:00").steps, [])
        self.assertEqual(estimate([("9am", 500), ("11:00", 900)], "10:00").steps, [])


if __name__ == "__main__":
    unittest.main()
