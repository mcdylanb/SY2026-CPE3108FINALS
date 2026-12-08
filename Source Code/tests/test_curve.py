"""Plot curve tests (#5): curve.curve_points(result) for Results from core.estimate(...).

Only the pure curve module is tested here; plot.py and gui.py need matplotlib/tkinter.
"""

import unittest

from solar_estimator.core import estimate
from solar_estimator.curve import curve_points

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


def value_at(points, minutes):
    """The curve's watts at an exact sampled time (fails if that time isn't sampled)."""
    for x, y in points:
        if abs(x - minutes) < 1e-9:
            return y
    raise AssertionError(f"time {minutes} not among the curve's points")


class LinearCurveTest(unittest.TestCase):
    def setUp(self):
        self.result = estimate(DAY, "09:00", method="linear")
        self.points = curve_points(self.result)

    def test_segment_runs_between_the_two_readings_used(self):
        self.assertEqual(self.points[0], (at("08:00"), 400.0))
        self.assertEqual(self.points[-1], (at("10:00"), 700.0))

    def test_midpoint_is_on_the_straight_line(self):
        # Halfway between (08:00, 400 W) and (10:00, 700 W) is 550 W at 09:00.
        self.assertAlmostEqual(value_at(self.points, at("09:00")), 550.0)
        self.assertAlmostEqual(value_at(self.points, at("09:00")), self.result.estimate)

    def test_points_are_in_time_order(self):
        times = [x for x, _ in self.points]
        self.assertEqual(times, sorted(times))
        self.assertGreaterEqual(len(self.points), 200)


class LagrangeCurveTest(unittest.TestCase):
    def test_passes_through_every_reading_used_and_the_estimate(self):
        result = estimate(DAY, "11:00", method="lagrange", points=3)
        points = curve_points(result)
        for reading in result.readings_used:
            with self.subTest(minutes=reading.minutes):
                self.assertAlmostEqual(value_at(points, reading.minutes), reading.watts)
        self.assertAlmostEqual(value_at(points, at("11:00")), result.estimate)

    def test_windowed_curve_spans_only_the_readings_used(self):
        result = estimate(DAY, "11:00", method="lagrange", points=3)
        points = curve_points(result)
        used_times = [reading.minutes for reading in result.readings_used]
        self.assertEqual(points[0][0], min(used_times))
        self.assertEqual(points[-1][0], max(used_times))
        self.assertGreater(points[0][0], at("06:00"))  # not a misleading full-day curve

    def test_all_spans_the_data_range(self):
        result = estimate(DAY, "11:00", method="lagrange", points="all")
        points = curve_points(result)
        self.assertEqual(points[0][0], at("06:00"))
        self.assertEqual(points[-1][0], at("16:00"))
        self.assertAlmostEqual(value_at(points, at("11:00")), result.estimate)

    def test_clamped_case_keeps_the_negative_swing(self):
        # Raw Estimate at 06:30 is -62.5 W, clamped to 0 W; the curve stays raw.
        result = estimate(
            [("06:00", 0), ("07:00", 0), ("08:00", 500)], "06:30",
            method="lagrange", points=3,
        )
        self.assertEqual(result.estimate, 0.0)
        points = curve_points(result)
        self.assertAlmostEqual(value_at(points, at("06:30")), -62.5)
        self.assertLess(min(y for _, y in points), 0.0)


class NoCurveTest(unittest.TestCase):
    def test_exact_match_has_no_curve(self):
        for method in ("linear", "lagrange"):
            with self.subTest(method=method):
                result = estimate(DAY, "10:00", method=method)
                self.assertTrue(result.exact_match)
                self.assertEqual(curve_points(result), [])

    def test_refused_result_has_no_curve(self):
        result = estimate(DAY, "20:00", method="linear")
        self.assertIsNotNone(result.error)
        self.assertEqual(curve_points(result), [])


if __name__ == "__main__":
    unittest.main()
