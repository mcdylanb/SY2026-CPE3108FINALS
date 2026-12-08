"""Linear Method tests, all through the single core.estimate(...) seam."""

import unittest

from solar_estimator.core import Reading, estimate


class LinearEstimateTest(unittest.TestCase):
    def test_midpoint_between_two_readings(self):
        # Hand computation:
        #   t0 = 10:00 = 600 min, P0 = 700 W
        #   t1 = 11:00 = 660 min, P1 = 785 W
        #   t  = 10:30 = 630 min
        #   P(t) = 700 + (785 - 700) * (630 - 600) / (660 - 600)
        #        = 700 + 85 * 30 / 60 = 700 + 42.5 = 742.5 W
        result = estimate([("10:00", 700), ("11:00", 785)], "10:30")
        self.assertIsNone(result.error)
        self.assertEqual(result.method, "linear")
        self.assertEqual(result.target_minutes, 630)
        self.assertAlmostEqual(result.estimate, 742.5)
        self.assertEqual(result.readings_used, [Reading(600, 700.0), Reading(660, 785.0)])

    def test_non_midpoint_uses_only_the_bracketing_pair(self):
        # Hand computation (Readings given out of order; core sorts them by time):
        #   sorted: 08:00 -> 200 W, 10:00 -> 700 W, 12:00 -> 1000 W
        #   Target 11:15 = 675 min lies between 10:00 (600) and 12:00 (720)
        #   P(t) = 700 + (1000 - 700) * (675 - 600) / (720 - 600)
        #        = 700 + 300 * 75 / 120 = 700 + 187.5 = 887.5 W
        result = estimate([("12:00", 1000), ("08:00", 200), ("10:00", 700)], "11:15")
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 887.5)
        self.assertEqual(result.readings_used, [Reading(600, 700.0), Reading(720, 1000.0)])

    def test_keeps_full_precision_internally(self):
        # Hand computation:
        #   t0 = 09:00 = 540, P0 = 100 W;  t1 = 09:03 = 543, P1 = 200 W
        #   Target 09:01 = 541
        #   P(t) = 100 + 100 * 1 / 3 = 133.333... W  (not rounded to 133.33)
        result = estimate([("09:00", 100), ("09:03", 200)], "09:01")
        self.assertAlmostEqual(result.estimate, 100 + 100 / 3, places=9)

    def test_target_outside_data_range_is_refused(self):
        result = estimate([("09:00", 500), ("11:00", 900)], "07:00")
        self.assertIsNone(result.estimate)
        self.assertIsNotNone(result.error)
        self.assertIn("outside the Data Range", result.error)
        self.assertEqual(result.readings_used, [])

    def test_bad_input_is_refused_not_raised(self):
        self.assertIsNotNone(estimate([("9am", 500), ("11:00", 900)], "10:00").error)
        self.assertIsNotNone(estimate([("09:00", "lots"), ("11:00", 900)], "10:00").error)
        self.assertIsNotNone(estimate([("09:00", 500), ("11:00", 900)], "25:00").error)


if __name__ == "__main__":
    unittest.main()
