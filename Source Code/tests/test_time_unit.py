"""Time formats (HH:MM and decimal hours) and the Dataset unit (W / kW).

Behaviour is tested through the core.estimate(...) seam; the small timefmt and units
helpers also get direct tests.
"""

import unittest

from solar_estimator import units
from solar_estimator.core import Reading, estimate
from solar_estimator.timefmt import format_time, parse_time


class TimeFormatThroughEstimateTest(unittest.TestCase):
    # Same Dataset as test_linear's midpoint case:
    #   10:00 -> 700 W, 11:00 -> 785 W, Target 10:30
    #   P = 700 + 85 * 30 / 60 = 742.5 W

    def test_hh_mm(self):
        result = estimate([("10:00", 700), ("11:00", 785)], "10:30")
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 742.5)

    def test_decimal_hours_as_text(self):
        result = estimate([("10", 700), ("11.0", 785)], "10.5")
        self.assertIsNone(result.error)
        self.assertEqual(result.target_minutes, 630)
        self.assertAlmostEqual(result.estimate, 742.5)

    def test_decimal_hours_as_numbers(self):
        result = estimate([(10, 700), (11.0, 785)], 10.5)
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 742.5)

    def test_mixed_formats_in_one_dataset(self):
        # 08:00 -> 200 W, 10:00 (typed "10.0") -> 700 W, 12:00 -> 1000 W
        # Target 11.25 h = 11:15 = 675 min, between 10:00 and 12:00:
        #   P = 700 + 300 * 75 / 120 = 887.5 W
        result = estimate([("12:00", 1000), (8, 200), ("10.0", 700)], "11.25")
        self.assertIsNone(result.error)
        self.assertEqual(result.target_minutes, 675)
        self.assertAlmostEqual(result.estimate, 887.5)
        self.assertEqual(result.readings_used, [Reading(600, 700.0), Reading(720, 1000.0)])

    def test_rejected_target_times(self):
        dataset = [("00:00", 0), ("23:59", 100)]
        for bad in ["24:00", "12:60", "-1", "25.0", "noon", "", "12:3", "1:2:3", -1, 24]:
            with self.subTest(target=bad):
                result = estimate(dataset, bad)
                self.assertIsNone(result.estimate)
                self.assertIsNotNone(result.error)
                self.assertTrue(result.error.startswith("Target Time"), result.error)

    def test_rejected_reading_times(self):
        for bad in ["24:00", "12:60", "-1", "25.0", "abc"]:
            with self.subTest(time=bad):
                result = estimate([(bad, 500), ("11:00", 900)], "11:00")
                self.assertIsNone(result.estimate)
                self.assertIn("Reading 1", result.error)
                self.assertIn(bad, result.error)


class ParseTimeTest(unittest.TestCase):
    def test_both_formats(self):
        self.assertEqual(parse_time("13:30"), 810)
        self.assertEqual(parse_time("9:05"), 545)
        self.assertEqual(parse_time("13.5"), 810)
        self.assertEqual(parse_time(13.5), 810)
        self.assertEqual(parse_time(" 0 "), 0)
        self.assertEqual(parse_time("23:59"), 1439)

    def test_decimal_hours_round_to_nearest_minute(self):
        self.assertEqual(parse_time(10.01), 601)  # 600.6 min -> 601
        self.assertEqual(parse_time(10.005), 600)  # 600.3 min -> 600
        self.assertEqual(parse_time(23.99), 1439)  # 1439.4 min -> 1439

    def test_rounding_up_to_midnight_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_time(23.995)  # 1439.7 min would round to 24:00

    def test_rejections_have_clear_messages(self):
        for bad in ["24:00", "12:60", "-1", "25.0", "24", float("nan"), float("inf")]:
            with self.subTest(raw=bad), self.assertRaises(ValueError):
                parse_time(bad)
        with self.assertRaisesRegex(ValueError, "00:00-23:59"):
            parse_time("24:00")
        with self.assertRaisesRegex(ValueError, "HH:MM"):
            parse_time("noon")
        with self.assertRaises(ValueError):
            parse_time(True)

    def test_format_is_always_hh_mm(self):
        self.assertEqual(format_time(parse_time("13.5")), "13:30")
        self.assertEqual(format_time(parse_time(9)), "09:00")


class KilowattDatasetTest(unittest.TestCase):
    def test_kw_dataset(self):
        # 10:00 -> 0.7 kW = 700 W, 11:00 -> 0.785 kW = 785 W, Target 10:30
        #   P = 742.5 W internally = 0.7425 kW, displayed "0.74 kW"
        result = estimate([("10:00", 0.7), ("11:00", "0.785")], "10:30", unit="kW")
        self.assertIsNone(result.error)
        self.assertEqual(result.unit, "kW")
        self.assertAlmostEqual(result.estimate, 742.5)  # watts internally
        self.assertAlmostEqual(result.raw_estimate, 742.5)
        self.assertEqual(result.readings_used, [Reading(600, 700.0), Reading(660, 785.0)])
        self.assertEqual(units.format_output(result.estimate, result.unit), "0.74 kW")

    def test_default_unit_is_watts(self):
        result = estimate([("10:00", 700), ("11:00", 785)], "10:30")
        self.assertEqual(result.unit, "W")
        self.assertEqual(units.format_output(result.estimate, result.unit), "742.50 W")

    def test_unit_is_case_insensitive(self):
        result = estimate([("10:00", 0.7), ("11:00", 0.785)], "10:30", unit="KW")
        self.assertEqual(result.unit, "kW")
        self.assertAlmostEqual(result.estimate, 742.5)

    def test_unknown_unit_is_refused(self):
        result = estimate([("10:00", 700), ("11:00", 785)], "10:30", unit="MW")
        self.assertIsNone(result.estimate)
        self.assertIn("unit", result.error)


class UnitHelpersTest(unittest.TestCase):
    def test_units(self):
        self.assertEqual(units.UNITS, ("W", "kW"))

    def test_conversions(self):
        self.assertAlmostEqual(units.to_watts(0.75, "kW"), 750.0)
        self.assertAlmostEqual(units.to_watts("750", "W"), 750.0)
        self.assertAlmostEqual(units.from_watts(750, "kW"), 0.75)
        self.assertAlmostEqual(units.from_watts(750, "W"), 750.0)

    def test_format_output_two_decimals(self):
        self.assertEqual(units.format_output(742.5, "W"), "742.50 W")
        self.assertEqual(units.format_output(742.5, "kW"), "0.74 kW")
        self.assertEqual(units.format_output(1234.5, "kW"), "1.23 kW")

    def test_format_number(self):
        self.assertEqual(units.format_number(0.7425), "0.7425")
        self.assertEqual(units.format_number(700.0), "700")
        self.assertEqual(units.format_number(0.0), "0")

    def test_unknown_unit(self):
        with self.assertRaises(ValueError):
            units.to_watts(1, "MW")


if __name__ == "__main__":
    unittest.main()


class ExactMatchKeepsUnitTest(unittest.TestCase):
    def test_exact_match_in_kw_dataset_reports_kw(self):
        result = estimate([("09:00", 0.5), ("11:00", 0.9)], "11:00", unit="kW")
        self.assertIsNone(result.error)
        self.assertTrue(result.exact_match)
        self.assertEqual(result.unit, "kW")
        self.assertAlmostEqual(result.estimate, 900.0)
