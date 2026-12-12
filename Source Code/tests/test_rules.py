"""Dataset and Target Time rules (#3), one test per rule, all through core.estimate(...)."""

import unittest

from solar_estimator.core import Reading, estimate


class DatasetRulesTest(unittest.TestCase):
    def assertRefused(self, result):
        self.assertIsNone(result.estimate)
        self.assertIsNotNone(result.error)
        self.assertEqual(result.readings_used, [])

    def test_fewer_than_two_readings_is_refused(self):
        result = estimate([("09:00", 500)], "09:00")
        self.assertRefused(result)
        self.assertIn("At least 2 Readings", result.error)

    def test_negative_output_is_refused_naming_the_reading(self):
        result = estimate([("09:00", 500), ("10:00", 700), ("12:00", -5)], "10:30")
        self.assertRefused(result)
        self.assertIn("Reading 3 (12:00)", result.error)
        self.assertIn("-5 W", result.error)

    def test_same_time_different_outputs_is_refused_naming_both(self):
        result = estimate([("09:00", 500), ("10:00", 700), ("10:00", 650)], "09:30")
        self.assertRefused(result)
        self.assertIn("Reading 2", result.error)
        self.assertIn("Reading 3", result.error)
        self.assertIn("10:00", result.error)

    def test_same_time_same_output_keeps_one_and_warns(self):
        # Hand computation after removing the duplicate 10:00 Reading:
        #   P(09:30) = 500 + (700 - 500) * 30 / 60 = 600 W
        result = estimate([("09:00", 500), ("10:00", 700), ("10:00", 700)], "09:30")
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 600.0)
        self.assertEqual(len(result.warnings), 1)
        self.assertIn("Reading 3 (10:00) duplicates Reading 2", result.warnings[0])

    def test_duplicates_leaving_one_reading_are_refused(self):
        result = estimate([("09:00", 500), ("09:00", 500)], "09:00")
        self.assertRefused(result)
        self.assertIn("At least 2 Readings", result.error)

    def test_out_of_order_readings_are_sorted_with_a_warning(self):
        # Sorted: 08:00 -> 200 W, 10:00 -> 600 W; P(09:00) = 200 + 400 * 60 / 120 = 400 W
        result = estimate([("10:00", 600), ("08:00", 200)], "09:00")
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 400.0)
        self.assertEqual(result.readings_used, [Reading(480, 200.0), Reading(600, 600.0)])
        self.assertIn("Readings were sorted by time.", result.warnings)

    def test_in_order_readings_give_no_warning(self):
        result = estimate([("08:00", 200), ("10:00", 600)], "09:00")
        self.assertEqual(result.warnings, [])

    def test_zero_output_is_allowed(self):
        # P(06:30) = 0 + (100 - 0) * 30 / 60 = 50 W
        result = estimate([("06:00", 0), ("07:00", 100)], "06:30")
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 50.0)


class TargetTimeRulesTest(unittest.TestCase):
    def test_target_outside_data_range_is_refused(self):
        for target in ("07:00", "11:01"):
            with self.subTest(target=target):
                result = estimate([("09:00", 500), ("11:00", 900)], target)
                self.assertIsNone(result.estimate)
                self.assertEqual(
                    result.error,
                    "Target Time is outside the Readings (09:00–11:00); "
                    "interpolation can't estimate beyond the data",
                )

    def test_target_on_a_reading_is_an_exact_match(self):
        result = estimate([("09:00", 500), ("10:00", 650), ("11:00", 900)], "10:00")
        self.assertIsNone(result.error)
        self.assertTrue(result.exact_match)
        self.assertEqual(result.estimate, 650.0)
        self.assertEqual(result.readings_used, [Reading(600, 650.0)])
        self.assertEqual(result.method, "linear")

    def test_target_on_data_range_edge_is_an_exact_match(self):
        result = estimate([("09:00", 500), ("11:00", 900)], "11:00")
        self.assertTrue(result.exact_match)
        self.assertEqual(result.estimate, 900.0)
        self.assertEqual(result.readings_used, [Reading(660, 900.0)])

    def test_interpolated_estimate_is_not_an_exact_match(self):
        result = estimate([("09:00", 500), ("11:00", 900)], "10:00")
        self.assertFalse(result.exact_match)


if __name__ == "__main__":
    unittest.main()
