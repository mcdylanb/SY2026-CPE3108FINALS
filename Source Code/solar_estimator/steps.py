"""Calculation steps: the working behind an Estimate, as human-readable lines.

describe(result) turns a successful Result into a list of lines for the Calculation
steps panel. It recomputes the arithmetic from the Result's own Readings Used and
Target Time, in the same order as methods.py, so the steps always agree with the
Estimate.

Conventions used in every line:
    x       the Target Time in minutes since midnight (the unit the Methods work in),
            also shown as HH:MM
    y       outputs, shown in the Dataset's unit (W or kW)
    numbers rounded to 4 significant figures (whole-minute times are shown exactly)

This module is pure: no tkinter, no matplotlib.
"""

import math

from . import units
from .timefmt import format_time

MINUS = "−"  # typographic minus, as in the clamp warning


def sig4(value):
    """A number to 4 significant figures, without exponent or trailing zeros.

    e.g. 742.5 -> "742.5", 0.0625 -> "0.0625", 1/3 -> "0.3333", 12346 -> "12350",
    -25 -> "−25".
    """
    value = float(value)
    if value == 0 or not math.isfinite(value):
        return "0" if value == 0 else str(value)
    decimals = 4 - 1 - math.floor(math.log10(abs(value)))
    rounded = round(value, decimals)
    if decimals > 0:
        text = f"{rounded:.{decimals}f}".rstrip("0").rstrip(".")
    else:
        text = f"{rounded:.0f}"
    if text in ("-0", ""):
        text = "0"
    return text.replace("-", MINUS)


def _num(value):
    """sig4, wrapped in brackets when negative so it reads clearly inside a formula."""
    text = sig4(value)
    return f"({text})" if text.startswith(MINUS) else text


def _out(watts, unit):
    """An output in the Dataset's unit, e.g. "742.5 W" or "0.7425 kW"."""
    return f"{sig4(units.from_watts(watts, unit))} {unit}"


def _target_line(x):
    return f"Target Time: {format_time(x)} → x = {x} min since midnight"


def _reading_lines(readings, unit):
    lines = ["Readings Used (x in min since midnight):"]
    for i, reading in enumerate(readings):
        y = sig4(units.from_watts(reading.watts, unit))
        lines.append(
            f"  (x_{i}, y_{i}) = ({reading.minutes}, {y} {unit})"
            f"   [{format_time(reading.minutes)}]"
        )
    return lines


def exact_match_steps(reading, unit):
    """One line: the Target Time is a Reading, so its output is the Estimate."""
    return [
        f"Target Time {format_time(reading.minutes)} (x = {reading.minutes}) matches a "
        f"Reading exactly, so its output {_out(reading.watts, unit)} is returned directly "
        "(no interpolation)."
    ]


def linear_steps(readings_used, target_minutes, unit):
    """Linear: the two bracketing Readings, the formula, substitution and result."""
    left, right = readings_used
    x = target_minutes
    x0, x1 = left.minutes, right.minutes
    y0, y1 = units.from_watts(left.watts, unit), units.from_watts(right.watts, unit)
    # Same arithmetic as methods.linear (in watts), converted for display.
    slope = (right.watts - left.watts) / (x1 - x0)
    value = left.watts + slope * (x - x0)
    return [
        "Method: Linear interpolation",
        _target_line(x),
        *_reading_lines(readings_used, unit),
        "y = y_0 + (y_1 − y_0)·(x − x_0)/(x_1 − x_0)",
        f"y = {_num(y0)} + ({_num(y1)} − {_num(y0)})·({x} − {x0})/({x1} − {x0})",
        f"y = {_num(y0)} + {_num(y1 - y0)}·{x - x0}/{x1 - x0}",
        f"y = {_out(value, unit)}",
    ]


def lagrange_steps(readings_used, target_minutes, unit):
    """Lagrange: each basis term L_i(x), each y_i·L_i(x), and their sum."""
    x = target_minutes
    lines = [
        f"Method: Lagrange interpolation ({len(readings_used)} points)",
        _target_line(x),
        *_reading_lines(readings_used, unit),
        "L_i(x) = Π over j ≠ i of (x − x_j)/(x_i − x_j)",
    ]
    terms = []  # y_i·L_i(x) in watts
    total = 0.0
    for i, reading_i in enumerate(readings_used):
        x_i = reading_i.minutes
        factors = []
        basis = 1.0
        for j, reading_j in enumerate(readings_used):
            if j == i:
                continue
            x_j = reading_j.minutes
            factors.append(f"({x} − {x_j})/({x_i} − {x_j})")
            basis *= (x - x_j) / (x_i - x_j)  # same order as methods.lagrange
        term = reading_i.watts * basis
        total += term
        terms.append(term)
        lines.append(f"L_{i}({x}) = {' · '.join(factors)} = {sig4(basis)}")
        lines.append(
            f"  y_{i}·L_{i} = {_num(units.from_watts(reading_i.watts, unit))} · "
            f"{_num(basis)} = {_out(term, unit)}"
        )
    summed = " + ".join(_num(units.from_watts(term, unit)) for term in terms)
    lines.append(f"P(x) = Σ y_i·L_i(x) = {summed} = {_out(total, unit)}")
    return lines, total


def describe(result):
    """The calculation steps for a Result; [] for a refusal."""
    if result.error or result.estimate is None:
        return []
    unit = result.unit
    if result.exact_match:
        return exact_match_steps(result.readings_used[0], unit)
    if result.method == "linear":
        lines = linear_steps(result.readings_used, result.target_minutes, unit)
    else:
        lines, _ = lagrange_steps(result.readings_used, result.target_minutes, unit)
    raw = result.raw_estimate if result.raw_estimate is not None else result.estimate
    if raw < 0:
        lines.append(
            f"Raw value {_out(raw, unit)} is negative; a panel can't produce negative "
            f"power, so the Estimate is clamped to 0 {unit}."
        )
    lines.append(
        f"Estimate: {_out(result.estimate, unit)} at {format_time(result.target_minutes)}"
    )
    return lines
