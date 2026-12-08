"""The core of the Solar Output Estimator.

estimate(...) is the single entry point used by both the GUI and the tests. It takes
raw user input, turns it into Readings, runs the chosen Method, and returns a Result.
It never raises for bad user input: problems come back in Result.error.

This module must not import tkinter or matplotlib.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import methods, rules, units
from .timefmt import parse_time


@dataclass(frozen=True)
class Reading:
    """One measured data point: a time of day and the output measured then."""

    minutes: int  # minutes since midnight
    watts: float  # always watts internally, whatever the Dataset's unit


@dataclass
class Result:
    """Everything the GUI needs to show after an estimation attempt."""

    estimate: float | None  # watts (internal); None when refused
    target_minutes: int | None
    readings_used: list[Reading]
    method: str  # "linear" (later "lagrange")
    warnings: list[str] = field(default_factory=list)
    error: str | None = None  # set when refused
    exact_match: bool = False
    raw_estimate: float | None = None
    steps: list[str] = field(default_factory=list)
    unit: str = "W"  # the Dataset's unit, for display only; values above stay in watts


# Method name -> function(readings, target_minutes) -> (estimate_watts, readings_used)
METHODS = {
    "linear": methods.linear,
}


def _refuse(message, method, target_minutes=None):
    """Build a Result that carries an error instead of an Estimate."""
    return Result(
        estimate=None,
        target_minutes=target_minutes,
        readings_used=[],
        method=method,
        error=message,
    )


def parse_readings(readings_raw, unit="W"):
    """Turn raw (time, output) pairs into Readings, kept in input order.

    Reading N in messages is the Nth pair given. Outputs are typed in the
    Dataset's unit (W or kW) and stored as watts. Raises ValueError.
    """
    readings = []
    for row_number, (raw_time, raw_output) in enumerate(readings_raw, start=1):
        try:
            minutes = parse_time(raw_time)
        except ValueError as exc:
            raise ValueError(f"Reading {row_number}: time {exc}") from None
        try:
            watts = units.to_watts(raw_output, unit)
        except (TypeError, ValueError):
            raise ValueError(
                f'Reading {row_number}: output "{raw_output}" is not a number.'
            ) from None
        readings.append(Reading(minutes, watts))
    return readings


def estimate(readings_raw, target_raw, method="linear", points=4, *, unit="W") -> Result:
    """Estimate the output at the Target Time from the given Readings.

    readings_raw: list of (time, output) pairs, e.g. [("09:00", 500), ("11:00", 900)]
    target_raw:   the Target Time, e.g. "10:30"
    method:       "linear" (the only Method so far)
    points:       how many Readings Lagrange should use (ignored by Linear)
    unit:         the Dataset's unit, "W" or "kW"; Reading outputs are typed in it.
                  Result.estimate and Reading.watts are always in watts.
    """
    method = str(method).strip().lower()
    if method not in METHODS:
        return _refuse(f'Unknown Method "{method}".', method)

    try:
        unit = units.normalise_unit(unit)
    except ValueError as exc:
        return _refuse(str(exc), method)

    try:
        readings = parse_readings(readings_raw, unit)
    except ValueError as exc:
        return _refuse(str(exc), method)

    try:
        target_minutes = parse_time(target_raw)
    except ValueError as exc:
        return _refuse(f"Target Time {exc}", method)

    # Dataset and Target Time rules (shared by every Method; see rules.py).
    try:
        readings, warnings = rules.validate_dataset(readings)
        rules.check_target(readings, target_minutes)
    except ValueError as exc:
        return _refuse(str(exc), method, target_minutes)

    match = rules.find_exact_match(readings, target_minutes)
    if match is not None:
        # No interpolation needed: the Estimate is the Reading itself.
        return Result(
            estimate=match.watts,
            target_minutes=target_minutes,
            readings_used=[match],
            method=method,
            warnings=warnings,
            exact_match=True,
            raw_estimate=match.watts,
            unit=unit,
        )

    try:
        value, used = METHODS[method](readings, target_minutes)
    except (ValueError, ZeroDivisionError) as exc:
        return _refuse(f"Could not estimate: {exc}", method, target_minutes)

    return Result(
        estimate=value,
        target_minutes=target_minutes,
        readings_used=list(used),
        method=method,
        warnings=warnings,
        raw_estimate=value,
        unit=unit,
    )
