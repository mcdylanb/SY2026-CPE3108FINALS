"""The core of the Solar Output Estimator.

estimate(...) is the single entry point used by both the GUI and the tests. It takes
raw user input, turns it into Readings, runs the chosen Method, and returns a Result.
It never raises for bad user input: problems come back in Result.error.

This module must not import tkinter or matplotlib.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import methods, units
from .timefmt import format_time, parse_time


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
    """Turn raw (time, output) pairs into Readings sorted by time. Raises ValueError.

    Outputs are typed in the Dataset's unit (W or kW) and stored as watts.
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
    readings.sort(key=lambda reading: reading.minutes)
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

    if len(readings) < 2:
        return _refuse("At least 2 Readings are needed to estimate.", method, target_minutes)

    first, last = readings[0].minutes, readings[-1].minutes
    if not first <= target_minutes <= last:
        return _refuse(
            f"Target Time {format_time(target_minutes)} is outside the Data Range "
            f"{format_time(first)}-{format_time(last)}.",
            method,
            target_minutes,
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
        raw_estimate=value,
        unit=unit,
    )
