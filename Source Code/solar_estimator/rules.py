"""Rules for a Dataset and a Target Time, shared by every Method.

These checks run before any interpolation, so Linear and Lagrange behave the same:

    - fewer than 2 Readings                      -> refuse
    - a Reading with negative output             -> refuse, naming that Reading
    - same time, different outputs               -> refuse, naming both Readings
    - same time, same output                     -> keep one, warn
    - Readings out of time order                 -> sort them, warn
    - zero output                                -> allowed
    - Target Time outside the Data Range         -> refuse
    - Target Time exactly equal to a Reading     -> that Reading is the Estimate

Refusals are raised as ValueError (core.estimate turns them into Result.error).
Readings are identified in messages by their 1-based position in the user's input
and their time, e.g. "Reading 3 (12:00)".

This module must not import tkinter or matplotlib.
"""

from __future__ import annotations

from .timefmt import format_time


def _watts_text(watts):
    """Show an output without a pointless ".0" (500.0 -> "500", 12.5 -> "12.5")."""
    return f"{watts:g}"


def _label(position, reading):
    return f"Reading {position} ({format_time(reading.minutes)})"


def validate_dataset(readings):
    """Check a Dataset and return (sorted Readings, warnings).

    readings: Readings in the order the user typed them (position 1 first).
    Returns the Readings sorted by time with exact duplicates removed, plus a list of
    warning messages. Raises ValueError when the Dataset must be refused.
    """
    for position, reading in enumerate(readings, start=1):
        if reading.watts < 0:
            raise ValueError(
                f"{_label(position, reading)} has negative output "
                f"{_watts_text(reading.watts)} W; solar output can't be negative."
            )

    warnings = []
    kept = []  # Readings in input order, duplicates removed
    first_seen = {}  # minutes -> (position, Reading) of the first Reading at that time
    for position, reading in enumerate(readings, start=1):
        earlier = first_seen.get(reading.minutes)
        if earlier is None:
            first_seen[reading.minutes] = (position, reading)
            kept.append(reading)
            continue
        earlier_position, earlier_reading = earlier
        if earlier_reading.watts != reading.watts:
            raise ValueError(
                f"Reading {earlier_position} and Reading {position} are both at "
                f"{format_time(reading.minutes)} but have different outputs "
                f"({_watts_text(earlier_reading.watts)} W and "
                f"{_watts_text(reading.watts)} W); remove the wrong one."
            )
        warnings.append(
            f"{_label(position, reading)} duplicates Reading {earlier_position}; "
            "kept only one."
        )

    if len(kept) < 2:
        if len(readings) >= 2:
            raise ValueError(
                "At least 2 Readings at different times are needed to estimate."
            )
        raise ValueError("At least 2 Readings are needed to estimate.")

    in_order = all(a.minutes < b.minutes for a, b in zip(kept, kept[1:]))
    if not in_order:
        kept.sort(key=lambda reading: reading.minutes)
        warnings.append("Readings were sorted by time.")

    return kept, warnings


def check_target(readings, target_minutes):
    """Refuse a Target Time outside the Data Range. readings must be sorted by time."""
    first, last = readings[0].minutes, readings[-1].minutes
    if not first <= target_minutes <= last:
        raise ValueError(
            f"Target Time is outside the Readings ({format_time(first)}–"
            f"{format_time(last)}); interpolation can't estimate beyond the data"
        )


def find_exact_match(readings, target_minutes):
    """Return the Reading taken exactly at the Target Time, or None."""
    for reading in readings:
        if reading.minutes == target_minutes:
            return reading
    return None
