"""Lagrange Method tests (#4), all through the single core.estimate(...) seam.

Hand calculations use hours for readability; the core works in minutes. Each basis
polynomial L_i is a ratio of time differences, so the unit doesn't change the result.
"""

import importlib.util
import unittest

from solar_estimator.core import Reading, estimate

HAVE_NUMPY = importlib.util.find_spec("numpy") is not None

# A bell-shaped day used by several tests.
DAY = [
    ("06:00", 0),
    ("08:00", 400),
    ("10:00", 700),
    ("12:00", 800),
    ("14:00", 600),
    ("16:00", 100),
]


def at(hhmm):
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


class LagrangeEstimateTest(unittest.TestCase):
    def test_three_points_hand_computed(self):
        # Readings (hours): x0 = 8 -> 200 W, x1 = 10 -> 600 W, x2 = 12 -> 800 W
        # Target x = 11
        #   L0 = (11-10)(11-12) / ((8-10)(8-12))   = (1)(-1) / ((-2)(-4)) = -1/8  = -0.125
        #   L1 = (11-8)(11-12)  / ((10-8)(10-12))  = (3)(-1) / ((2)(-2))  =  3/4  =  0.75
        #   L2 = (11-8)(11-10)  / ((12-8)(12-10))  = (3)(1)  / ((4)(2))   =  3/8  =  0.375
        #   P  = 200(-0.125) + 600(0.75) + 800(0.375) = -25 + 450 + 300 = 725 W
        result = estimate(
            [("08:00", 200), ("10:00", 600), ("12:00", 800)], "11:00",
            method="lagrange", points=3,
        )
        self.assertIsNone(result.error)
        self.assertEqual(result.method, "lagrange")
        self.assertAlmostEqual(result.estimate, 725.0)
        self.assertAlmostEqual(result.raw_estimate, 725.0)
        self.assertEqual(result.warnings, [])

    def test_four_points_hand_computed_with_sliding_window(self):
        # Target 11:00 in DAY. Distances: 06:00 5h, 08:00 3h, 10:00 1h, 12:00 1h,
        # 14:00 3h, 16:00 5h -> the 4 nearest are 08, 10, 12, 14 (hours 8, 10, 12, 14).
        # Target x = 11
        #   L0 = (11-10)(11-12)(11-14) / ((8-10)(8-12)(8-14))     = 3 / -48  = -0.0625
        #   L1 = (11-8)(11-12)(11-14)  / ((10-8)(10-12)(10-14))   = 9 / 16   =  0.5625
        #   L2 = (11-8)(11-10)(11-14)  / ((12-8)(12-10)(12-14))   = -9 / -16 =  0.5625
        #   L3 = (11-8)(11-10)(11-12)  / ((14-8)(14-10)(14-12))   = -3 / 48  = -0.0625
        #   P  = 400(-0.0625) + 700(0.5625) + 800(0.5625) + 600(-0.0625)
        #      = -25 + 393.75 + 450 - 37.5 = 781.25 W
        result = estimate(DAY, "11:00", method="lagrange", points=4)
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 781.25)
        self.assertEqual(
            result.readings_used,
            [Reading(at("08:00"), 400.0), Reading(at("10:00"), 700.0),
             Reading(at("12:00"), 800.0), Reading(at("14:00"), 600.0)],
        )

    def test_distance_tie_goes_to_the_earlier_reading(self):
        # Target 11:00, 3 points: 10:00 and 12:00 (1h away) are in; 08:00 and 14:00
        # are both 3h away, so the earlier one (08:00) wins the last slot.
        # Same basis values as the 3-point test (nodes 8, 10, 12; x = 11):
        #   P = 400(-0.125) + 700(0.75) + 800(0.375) = -50 + 525 + 300 = 775 W
        result = estimate(DAY, "11:00", method="lagrange", points=3)
        self.assertIsNone(result.error)
        self.assertEqual(
            result.readings_used,
            [Reading(at("08:00"), 400.0), Reading(at("10:00"), 700.0),
             Reading(at("12:00"), 800.0)],
        )
        self.assertAlmostEqual(result.estimate, 775.0)

    def test_window_can_sit_on_one_side_of_the_target(self):
        # Target 06:30, 2 points: nearest are 06:00 (0.5h) and 08:00 (1.5h).
        # 3 points: next is 10:00 (3.5h), all after the target.
        result = estimate(DAY, "06:30", method="lagrange", points=3)
        self.assertEqual(
            [r.minutes for r in result.readings_used], [at("06:00"), at("08:00"), at("10:00")]
        )

    def test_fewer_readings_than_points_uses_all_and_warns(self):
        result = estimate(
            [("08:00", 200), ("10:00", 600), ("12:00", 800)], "11:00",
            method="lagrange", points=4,
        )
        self.assertIsNone(result.error)
        self.assertEqual(len(result.readings_used), 3)
        self.assertAlmostEqual(result.estimate, 725.0)  # same as the 3-point hand calc
        self.assertEqual(
            result.warnings, ["Only 3 Readings available; using all 3 (asked for 4)"]
        )

    def test_all_uses_every_reading(self):
        # Readings sampled from P(h) = 10(h - 6)(12 - h), a quadratic:
        #   6 -> 0, 7 -> 50, 8 -> 80, 9 -> 90, 10 -> 80, 11 -> 50
        # A degree-5 Lagrange polynomial through 6 points of a quadratic is that
        # quadratic, so P(8.5) = 10(2.5)(3.5) = 87.5 W.
        readings = [("06:00", 0), ("07:00", 50), ("08:00", 80),
                    ("09:00", 90), ("10:00", 80), ("11:00", 50)]
        result = estimate(readings, "08:30", method="lagrange", points="All")
        self.assertIsNone(result.error)
        self.assertEqual(len(result.readings_used), 6)
        self.assertAlmostEqual(result.estimate, 87.5)
        self.assertEqual(result.warnings, [])

    def test_negative_estimate_is_clamped_to_zero_with_warning(self):
        # Readings (hours): 6 -> 0 W, 7 -> 0 W, 8 -> 500 W; target x = 6.5
        #   Only y2 is non-zero, so P = 500 * L2
        #   L2 = (6.5-6)(6.5-7) / ((8-6)(8-7)) = (0.5)(-0.5) / 2 = -0.125
        #   P  = 500(-0.125) = -62.5 W  -> clamped to 0 W
        result = estimate(
            [("06:00", 0), ("07:00", 0), ("08:00", 500)], "06:30",
            method="lagrange", points=3,
        )
        self.assertIsNone(result.error)
        self.assertEqual(result.estimate, 0.0)
        self.assertAlmostEqual(result.raw_estimate, -62.5)
        self.assertEqual(
            result.warnings,
            ["Raw estimate −62.50 W was clamped to 0 W: "
             "a panel can't produce negative power"],
        )

    def test_points_given_as_text_are_accepted(self):
        result = estimate(DAY, "11:00", method="Lagrange", points="3")
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 775.0)

    def test_invalid_points_are_refused(self):
        for bad in (1, 7, 0, "abc", "", None, "2.5"):
            with self.subTest(points=bad):
                result = estimate(DAY, "11:00", method="lagrange", points=bad)
                self.assertIsNone(result.estimate)
                self.assertIsNotNone(result.error)
                self.assertIn("Points", result.error)

    def test_linear_ignores_points(self):
        result = estimate(DAY, "11:00", method="linear", points="nonsense")
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 750.0)  # midpoint of 700 and 800
        self.assertAlmostEqual(result.raw_estimate, result.estimate)


class LagrangeSharesTheRulesTest(unittest.TestCase):
    """The Dataset/Target Time rules (#3) behave the same under both Methods."""

    def test_exact_match_returns_the_reading(self):
        for method in ("linear", "lagrange"):
            with self.subTest(method=method):
                result = estimate(DAY, "12:00", method=method, points=4)
                self.assertIsNone(result.error)
                self.assertTrue(result.exact_match)
                self.assertEqual(result.estimate, 800.0)
                self.assertEqual(result.readings_used, [Reading(at("12:00"), 800.0)])

    def test_target_outside_data_range_is_refused(self):
        linear = estimate(DAY, "17:00", method="linear")
        lagrange = estimate(DAY, "17:00", method="lagrange", points=4)
        self.assertIsNone(lagrange.estimate)
        self.assertEqual(lagrange.readings_used, [])
        self.assertIn("outside the Readings", lagrange.error)
        self.assertEqual(lagrange.error, linear.error)

    def test_unsorted_and_duplicate_readings_are_handled_the_same(self):
        messy = [("12:00", 800), ("08:00", 200), ("10:00", 600), ("10:00", 600)]
        result = estimate(messy, "11:00", method="lagrange", points=3)
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 725.0)
        self.assertEqual(len(result.warnings), 2)  # duplicate kept once + sorted


@unittest.skipUnless(HAVE_NUMPY, "numpy not installed; optional cross-check skipped")
class LagrangeNumpyCrossCheckTest(unittest.TestCase):
    """Independent check: numpy.polyfit through the same Readings Used (tests only)."""

    def test_matches_numpy_polyfit(self):
        import numpy

        for points in (2, 3, 4, 5, 6):
            for target in ("07:15", "09:40", "11:00", "13:20", "15:05"):
                with self.subTest(points=points, target=target):
                    result = estimate(DAY, target, method="lagrange", points=points)
                    xs = [r.minutes / 60 for r in result.readings_used]
                    ys = [r.watts for r in result.readings_used]
                    coefficients = numpy.polyfit(xs, ys, len(xs) - 1)
                    expected = float(numpy.polyval(coefficients, at(target) / 60))
                    self.assertAlmostEqual(result.raw_estimate, expected, places=6)


if __name__ == "__main__":
    unittest.main()


class ClampWarningUsesDatasetUnitTest(unittest.TestCase):
    def test_clamp_warning_in_kw_dataset(self):
        from solar_estimator.core import _clamp_warning
        self.assertEqual(
            _clamp_warning(-62.5, "kW"),
            "Raw estimate −0.06 kW was clamped to 0 kW: a panel can't produce negative power",
        )
