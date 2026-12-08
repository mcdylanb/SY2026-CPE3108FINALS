"""CSV load/save (#7) and the sample Datasets in Source Code/samples/."""

import os
import tempfile
import unittest

from solar_estimator import core
from solar_estimator.csvio import load_dataset, save_dataset
from solar_estimator.timefmt import parse_time

SAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples")


def sample(name):
    return os.path.join(SAMPLES, name)


def lagrange(points, x):
    """Hand-written Lagrange polynomial through (x_i, y_i) points, evaluated at x."""
    total = 0.0
    for i, (xi, yi) in enumerate(points):
        basis = 1.0
        for j, (xj, _) in enumerate(points):
            if j != i:
                basis *= (x - xj) / (xi - xj)
        total += yi * basis
    return total


class RoundTripTest(unittest.TestCase):
    def test_save_then_load_gives_identical_rows_and_unit(self):
        rows = [("06:00", "0"), ("07:30", "0.18"), ("12:00", "0.95"), ("18:00", "0")]
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "dataset.csv")
            save_dataset(path, rows, "kW")
            self.assertEqual(load_dataset(path), (rows, "kW"))

    def test_save_writes_times_as_hh_mm(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "dataset.csv")
            save_dataset(path, [("7.5", "180"), ("9", 500.0)], "w")
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "time,output_W\n07:30,180\n09:00,500\n")

    def test_save_refuses_an_invalid_row(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "dataset.csv")
            with self.assertRaisesRegex(ValueError, "Reading 2"):
                save_dataset(path, [("06:00", "0"), ("25:00", "1")], "W")
            self.assertFalse(os.path.exists(path))


class HeaderTest(unittest.TestCase):
    def test_watts_header(self):
        self.assertEqual(load_dataset("time,output_W\n06:00,0\n07:00,100\n")[1], "W")

    def test_kilowatts_header_any_case(self):
        rows, unit = load_dataset("Time,OUTPUT_KW\n06:00,0\n07:00,0.1\n")
        self.assertEqual(unit, "kW")
        self.assertEqual(rows, [("06:00", "0"), ("07:00", "0.1")])

    def test_missing_header_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Line 1: missing header"):
            load_dataset("06:00,0\n07:00,100\n")

    def test_unknown_unit_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'Line 1: unknown unit "MW"'):
            load_dataset("time,output_MW\n06:00,0\n07:00,1\n")

    def test_empty_file_is_refused(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            load_dataset("# only a comment\n\n")


class ParsingTest(unittest.TestCase):
    def test_comments_and_blank_lines_are_skipped(self):
        text = "# a comment\n\ntime,output_W\n# another\n06:00,0\n\n   \n7.5,180\n"
        self.assertEqual(load_dataset(text), ([("06:00", "0"), ("7.5", "180")], "W"))

    def test_rows_keep_file_order(self):
        rows, _ = load_dataset("time,output_W\n12:00,900\n06:00,0\n")
        self.assertEqual(rows, [("12:00", "900"), ("06:00", "0")])

    def test_every_bad_line_is_reported_with_its_line_number(self):
        text = (
            "time,output_W\n"   # line 1
            "06:00,0\n"         # line 2
            "# comment\n"       # line 3
            "12:75,500\n"       # line 4: bad time
            "13:00,lots\n"      # line 5: bad output
            "14:00,1,2\n"       # line 6: too many values
            "15:00,300\n"       # line 7
        )
        with self.assertRaises(ValueError) as caught:
            load_dataset(text)
        message = str(caught.exception)
        self.assertIn("Line 4: time \"12:75\"", message)
        self.assertIn("Line 5: output \"lots\" is not a number", message)
        self.assertIn("Line 6: expected 2 values", message)
        self.assertNotIn("Line 7", message)

    def test_dataset_rules_cite_line_numbers(self):
        with self.assertRaisesRegex(ValueError, r"Line 4 \(07:00\) has negative output"):
            load_dataset("time,output_W\n06:00,0\n\n07:00,-5\n")
        with self.assertRaisesRegex(ValueError, "Line 2 and Line 4 are both at 06:00"):
            load_dataset("time,output_W\n06:00,0\n07:00,100\n06:00,10\n")


class SampleDatasetsTest(unittest.TestCase):
    def test_clear_day_estimates_without_warnings(self):
        rows, unit = load_dataset(sample("clear_day.csv"))
        self.assertEqual(unit, "W")
        self.assertEqual(len(rows), 13)
        result = core.estimate(rows, "12:30", unit=unit)
        self.assertIsNone(result.error)
        self.assertEqual(result.warnings, [])
        # Hand computation: 980 + (920 - 980) * 30/60 = 950 W
        self.assertAlmostEqual(result.estimate, 950.0)
        peak = max(rows, key=lambda row: float(row[1]))
        self.assertEqual(peak[0], "12:00")

    def test_cloudy_day_has_a_dip_at_13(self):
        rows, unit = load_dataset(sample("cloudy_day.csv"))
        outputs = {time: float(output) for time, output in rows}
        self.assertLess(outputs["13:00"], outputs["12:00"] / 2)
        self.assertLess(outputs["13:00"], outputs["14:00"] / 2)
        result = core.estimate(rows, "13:30", unit=unit)
        self.assertIsNone(result.error)
        self.assertEqual(result.warnings, [])
        # Linear: (320 + 760) / 2 = 540 W. A 4-point Lagrange through 11:00-14:00
        # gives 296.25 W, so the two Methods disagree by far more than 50 W.
        self.assertAlmostEqual(result.estimate, 540.0)
        points = [(parse_time(t) / 60, float(p)) for t, p in rows if t in
                  ("11:00", "12:00", "13:00", "14:00")]
        self.assertAlmostEqual(lagrange(points, 13.5), 296.25)
        self.assertGreater(abs(lagrange(points, 13.5) - result.estimate), 50)

    def test_sparse_four_point_lagrange_goes_negative_inside_data_range(self):
        rows, unit = load_dataset(sample("sparse.csv"))
        self.assertEqual(len(rows), 4)
        points = [(parse_time(t) / 60, float(p)) for t, p in rows]
        first, last = points[0][0], points[-1][0]
        lowest = min(lagrange(points, first + k / 60) for k in range(int((last - first) * 60) + 1))
        self.assertLess(lowest, 0)
        self.assertLess(lagrange(points, 7.0), -100)  # about -121 W at 07:00
        # Linear stays sensible: 0 + 250 * 60/210 = 71.43 W at 07:00.
        result = core.estimate(rows, "07:00", unit=unit)
        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.estimate, 250 * 60 / 210)

    def test_messy_loads_and_estimates_with_warnings(self):
        rows, unit = load_dataset(sample("messy.csv"))
        self.assertEqual(unit, "W")
        self.assertEqual(len(rows), 8)
        result = core.estimate(rows, "09:00", unit=unit)
        self.assertIsNone(result.error)
        # Hand computation between 08:00 (350 W) and 10:00 (760 W): 555 W
        self.assertAlmostEqual(result.estimate, 555.0)
        joined = " ".join(result.warnings)
        self.assertIn("duplicates", joined)
        self.assertIn("sorted", joined)

    def test_invalid_is_refused_with_line_numbers(self):
        with self.assertRaises(ValueError) as caught:
            load_dataset(sample("invalid.csv"))
        message = str(caught.exception)
        self.assertIn('Line 7: time "12:75"', message)
        self.assertIn("Line 6 and Line 8 are both at 11:00", message)

    def test_every_sample_starts_with_a_comment(self):
        for name in ("clear_day", "cloudy_day", "sparse", "messy", "invalid"):
            with open(sample(f"{name}.csv"), encoding="utf-8") as handle:
                self.assertTrue(handle.readline().startswith("#"), name)


if __name__ == "__main__":
    unittest.main()
